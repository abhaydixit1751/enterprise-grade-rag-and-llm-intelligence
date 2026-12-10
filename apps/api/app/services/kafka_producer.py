"""Kafka producer for publishing document ingestion events."""
from __future__ import annotations

import json
from functools import lru_cache
from typing import Any, Dict

from app.core.config import settings


class KafkaProducerService:
    def __init__(self):
        self._producer = None

    async def _get_producer(self):
        if self._producer is None:
            try:
                from aiokafka import AIOKafkaProducer
                self._producer = AIOKafkaProducer(
                    bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                    value_serializer=lambda v: json.dumps(v).encode(),
                )
                await self._producer.start()
            except Exception as e:
                # Fall back to in-memory queue if Kafka is unavailable
                self._producer = _InMemoryProducer()
        return self._producer

    async def send_ingestion_event(self, event: Dict[str, Any]) -> None:
        try:
            producer = await self._get_producer()
            await producer.send(settings.KAFKA_TOPIC_DOCUMENT_INGESTION, event)
        except Exception as e:
            # Log and fall through — the document is already saved in DB
            import structlog
            logger = structlog.get_logger()
            logger.warning("kafka_send_failed", error=str(e), event=event)

    async def close(self) -> None:
        if self._producer and hasattr(self._producer, "stop"):
            await self._producer.stop()


class _InMemoryProducer:
    """Fallback in-process producer for environments without Kafka."""
    _queue: list = []

    async def send(self, topic: str, value: Any) -> None:
        self._queue.append({"topic": topic, "value": value})

    async def stop(self) -> None:
        pass


_producer_instance: KafkaProducerService | None = None


def get_kafka_producer() -> KafkaProducerService:
    global _producer_instance
    if _producer_instance is None:
        _producer_instance = KafkaProducerService()
    return _producer_instance
