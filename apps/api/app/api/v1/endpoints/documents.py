"""Document upload and management endpoints."""
from __future__ import annotations

import hashlib
import io
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import CurrentUser, DBSession
from app.models.document import Document, DocumentStatus, DocumentType
from app.schemas.document import DocumentListResponse, DocumentResponse
from app.services.storage import get_storage_service
from app.services.kafka_producer import get_kafka_producer

router = APIRouter(prefix="/documents", tags=["Documents"])


def _infer_type(filename: str) -> DocumentType:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    try:
        return DocumentType(ext)
    except ValueError:
        raise HTTPException(status_code=415, detail=f"Unsupported file type: .{ext}")


@router.post("/upload", response_model=DocumentResponse, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    workspace_id: uuid.UUID = Form(...),
    name: Optional[str] = Form(None),
    db: AsyncSession = Depends(lambda: None),  # resolved below
    current_user: object = Depends(lambda: None),
):
    # NOTE: real injection via proper depends — see router mounting
    raise HTTPException(500, "Use the properly-wired router")


@router.post("/", response_model=DocumentResponse, status_code=201)
async def upload_document_v2(
    file: UploadFile,
    workspace_id: uuid.UUID = Form(...),
    name: Optional[str] = Form(None),
    db: DBSession = None,
    current_user: CurrentUser = None,
):
    ext = (file.filename or "").rsplit(".", 1)[-1].lower()
    if ext not in settings.allowed_extensions:
        raise HTTPException(status_code=415, detail=f"Unsupported file type: .{ext}")

    contents = await file.read()
    if len(contents) > settings.UPLOAD_MAX_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File too large")

    content_hash = hashlib.sha256(contents).hexdigest()

    # Dedup: check if same content already exists in this workspace
    existing = await db.execute(
        select(Document).where(
            Document.workspace_id == workspace_id,
            Document.content_hash == content_hash,
            Document.deleted_at.is_(None),
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Document with identical content already exists")

    doc_id = uuid.uuid4()
    storage_key = f"workspaces/{workspace_id}/documents/{doc_id}/{file.filename}"

    storage = get_storage_service()
    await storage.upload(storage_key, io.BytesIO(contents), content_type=file.content_type or "application/octet-stream")

    doc = Document(
        id=doc_id,
        workspace_id=workspace_id,
        uploaded_by_id=current_user.id,
        name=name or file.filename,
        original_filename=file.filename,
        file_type=_infer_type(file.filename),
        file_size=len(contents),
        storage_key=storage_key,
        content_hash=content_hash,
        status=DocumentStatus.UPLOADED,
    )
    db.add(doc)
    await db.flush()

    # Publish ingestion event to Kafka
    producer = get_kafka_producer()
    await producer.send_ingestion_event({
        "document_id": str(doc.id),
        "workspace_id": str(workspace_id),
        "storage_key": storage_key,
        "file_type": ext,
    })

    return doc


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    workspace_id: uuid.UUID = Query(...),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    db: DBSession = None,
    current_user: CurrentUser = None,
):
    q = select(Document).where(
        Document.workspace_id == workspace_id,
        Document.deleted_at.is_(None),
    )
    if status_filter:
        q = q.where(Document.status == status_filter)

    total_q = select(func.count()).select_from(q.subquery())
    total = (await db.execute(total_q)).scalar_one()

    q = q.order_by(Document.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(q)
    items = result.scalars().all()

    return DocumentListResponse(items=list(items), total=total, page=page, page_size=page_size)


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(document_id: uuid.UUID, db: DBSession = None, current_user: CurrentUser = None):
    result = await db.execute(select(Document).where(Document.id == document_id, Document.deleted_at.is_(None)))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(404, "Document not found")
    return doc


@router.delete("/{document_id}", status_code=204)
async def delete_document(document_id: uuid.UUID, db: DBSession = None, current_user: CurrentUser = None):
    result = await db.execute(select(Document).where(Document.id == document_id, Document.deleted_at.is_(None)))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(404, "Document not found")
    doc.soft_delete()
    return None


@router.post("/{document_id}/reprocess", status_code=202)
async def reprocess_document(document_id: uuid.UUID, db: DBSession = None, current_user: CurrentUser = None):
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(404, "Document not found")
    doc.status = DocumentStatus.UPLOADED
    doc.error_message = None
    producer = get_kafka_producer()
    await producer.send_ingestion_event({
        "document_id": str(doc.id),
        "workspace_id": str(doc.workspace_id),
        "storage_key": doc.storage_key,
        "file_type": doc.file_type.value,
    })
    return {"detail": "Reprocessing initiated"}


@router.get("/{document_id}/status")
async def get_document_status(document_id: uuid.UUID, db: DBSession = None, current_user: CurrentUser = None):
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(404, "Document not found")
    return {
        "id": str(doc.id),
        "status": doc.status.value,
        "chunk_count": doc.chunk_count,
        "error_message": doc.error_message,
        "processing_started_at": doc.processing_started_at,
        "processing_completed_at": doc.processing_completed_at,
    }
