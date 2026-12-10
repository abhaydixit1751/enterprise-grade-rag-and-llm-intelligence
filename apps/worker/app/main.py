"""Background worker: consumes Kafka document ingestion events and processes documents."""
from __future__ import annotations

import asyncio
import json
import logging
import sys
import uuid
from datetime import datetime, timezone

import structlog

# Ensure the api app package is importable
sys.path.insert(0, "/app")
sys.path.insert(0, "../../apps/api")

logger = structlog.get_logger()


async def process_document(event: dict) -> None:
    """Full document ingestion pipeline for one document."""
    document_id = event["document_id"]
    workspace_id = event["workspace_id"]
    storage_key = event["storage_key"]
    file_type = event["file_type"]

    logger.info("processing_document", document_id=document_id, file_type=file_type)

    from app.db.session import AsyncSessionLocal
    from app.models.document import Document, DocumentStatus
    from sqlalchemy import select
    from app.services.storage import get_storage_service
    from ai.ingestion.document_processor import DocumentProcessor
    from app.services.vector_store import get_vector_store
    from app.services.embedding_service import get_embedding_service

    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(select(Document).where(Document.id == uuid.UUID(document_id)))
            doc = result.scalar_one_or_none()
            if not doc:
                logger.error("document_not_found", document_id=document_id)
                return

            # Mark as processing
            doc.status = DocumentStatus.PROCESSING
            doc.processing_started_at = datetime.now(timezone.utc).isoformat()
            await db.commit()

            # Download file
            storage = get_storage_service()
            file_bytes = await storage.download(storage_key)
            filename = storage_key.rsplit("/", 1)[-1]

            # Parse document
            doc.status = DocumentStatus.PARSING
            await db.commit()

            processor = DocumentProcessor()
            processed = processor.process(file_bytes, filename, document_id, workspace_id)
            doc.page_count = processed.page_count
            doc.has_ocr = processed.has_ocr
            doc.ocr_confidence = processed.ocr_confidence

            # Chunk
            doc.status = DocumentStatus.CHUNKING
            await db.commit()

            # Embed and index
            doc.status = DocumentStatus.EMBEDDING
            await db.commit()

            from app.models.document import DocumentChunk
            vector_store = get_vector_store()
            embedder = get_embedding_service()

            chunk_records = []
            vector_payloads = []

            for chunk_data in processed.chunks:
                qdrant_id = str(uuid.uuid4())
                db_chunk = DocumentChunk(
                    document_id=uuid.UUID(document_id),
                    workspace_id=uuid.UUID(workspace_id),
                    chunk_index=chunk_data.chunk_index,
                    content=chunk_data.content,
                    content_type=chunk_data.content_type,
                    page_number=chunk_data.page_number,
                    section_title=chunk_data.section_title,
                    qdrant_id=qdrant_id,
                    embedding_model=embedder.model_name,
                    char_count=len(chunk_data.content),
                )
                db.add(db_chunk)
                chunk_records.append(db_chunk)

                vector_payloads.append({
                    "qdrant_id": qdrant_id,
                    "content": chunk_data.content,
                    "document_id": document_id,
                    "workspace_id": workspace_id,
                    "document_name": doc.name,
                    "page_number": chunk_data.page_number,
                    "content_type": chunk_data.content_type,
                })

            # Batch upsert to Qdrant
            if vector_payloads:
                await vector_store.upsert_chunks(workspace_id, vector_payloads)

            # Mark indexed
            doc.status = DocumentStatus.INDEXED
            doc.chunk_count = len(processed.chunks)
            doc.processing_completed_at = datetime.now(timezone.utc).isoformat()
            await db.commit()

            logger.info("document_indexed", document_id=document_id, chunks=len(processed.chunks))

        except Exception as e:
            logger.error("document_processing_failed", document_id=document_id, error=str(e))
            try:
                result = await db.execute(select(Document).where(Document.id == uuid.UUID(document_id)))
                doc = result.scalar_one_or_none()
                if doc:
                    doc.status = DocumentStatus.FAILED
                    doc.error_message = str(e)[:500]
                    await db.commit()
            except Exception:
                pass


async def start_kafka_consumer() -> None:
    """Start the Kafka consumer loop."""
    from app.core.config import settings

    try:
        from aiokafka import AIOKafkaConsumer
        consumer = AIOKafkaConsumer(
            settings.KAFKA_TOPIC_DOCUMENT_INGESTION,
            bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
            group_id=settings.KAFKA_CONSUMER_GROUP,
            value_deserializer=lambda v: json.loads(v.decode()),
            auto_offset_reset="earliest",
        )
        await consumer.start()
        logger.info("kafka_consumer_started")

        try:
            async for msg in consumer:
                event = msg.value
                await process_document(event)
        finally:
            await consumer.stop()

    except Exception as e:
        logger.warning("kafka_unavailable", error=str(e), fallback="polling_mode")
        # Fallback: poll the in-memory queue from the producer
        await _poll_fallback_queue()


async def _poll_fallback_queue() -> None:
    """Process events from the in-process fallback queue when Kafka is unavailable."""
    from app.services.kafka_producer import _InMemoryProducer
    from app.core.config import settings

    logger.info("using_fallback_queue")
    while True:
        queue = _InMemoryProducer._queue
        while queue:
            msg = queue.pop(0)
            if msg.get("topic") == settings.KAFKA_TOPIC_DOCUMENT_INGESTION:
                await process_document(msg["value"])
        await asyncio.sleep(2)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(start_kafka_consumer())
