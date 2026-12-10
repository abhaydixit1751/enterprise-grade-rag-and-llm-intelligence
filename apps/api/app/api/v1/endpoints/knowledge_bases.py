"""Knowledge base CRUD endpoints."""
from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import CurrentUser, DBSession
from app.models.document import KnowledgeBase, KnowledgeBaseDocument, Document
from app.schemas.document import (
    AddDocumentsToKBRequest,
    KnowledgeBaseCreate,
    KnowledgeBaseResponse,
    KnowledgeBaseUpdate,
)

router = APIRouter(prefix="/knowledge-bases", tags=["Knowledge Bases"])


@router.post("", response_model=KnowledgeBaseResponse, status_code=201)
async def create_kb(
    payload: KnowledgeBaseCreate,
    workspace_id: uuid.UUID = Query(...),
    db: DBSession = None,
    current_user: CurrentUser = None,
):
    kb = KnowledgeBase(workspace_id=workspace_id, **payload.model_dump())
    db.add(kb)
    await db.flush()
    return kb


@router.get("", response_model=List[KnowledgeBaseResponse])
async def list_kbs(
    workspace_id: uuid.UUID = Query(...),
    db: DBSession = None,
    current_user: CurrentUser = None,
):
    result = await db.execute(
        select(KnowledgeBase).where(
            KnowledgeBase.workspace_id == workspace_id,
            KnowledgeBase.deleted_at.is_(None),
        )
    )
    return result.scalars().all()


@router.get("/{kb_id}", response_model=KnowledgeBaseResponse)
async def get_kb(kb_id: uuid.UUID, db: DBSession = None, current_user: CurrentUser = None):
    result = await db.execute(
        select(KnowledgeBase).where(KnowledgeBase.id == kb_id, KnowledgeBase.deleted_at.is_(None))
    )
    kb = result.scalar_one_or_none()
    if not kb:
        raise HTTPException(404, "Knowledge base not found")
    return kb


@router.patch("/{kb_id}", response_model=KnowledgeBaseResponse)
async def update_kb(
    kb_id: uuid.UUID,
    payload: KnowledgeBaseUpdate,
    db: DBSession = None,
    current_user: CurrentUser = None,
):
    result = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id == kb_id))
    kb = result.scalar_one_or_none()
    if not kb:
        raise HTTPException(404, "Knowledge base not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(kb, field, value)
    return kb


@router.delete("/{kb_id}", status_code=204)
async def delete_kb(kb_id: uuid.UUID, db: DBSession = None, current_user: CurrentUser = None):
    result = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id == kb_id))
    kb = result.scalar_one_or_none()
    if not kb:
        raise HTTPException(404, "Knowledge base not found")
    kb.soft_delete()
    return None


@router.post("/{kb_id}/documents", status_code=200)
async def add_documents_to_kb(
    kb_id: uuid.UUID,
    payload: AddDocumentsToKBRequest,
    db: DBSession = None,
    current_user: CurrentUser = None,
):
    result = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id == kb_id))
    kb = result.scalar_one_or_none()
    if not kb:
        raise HTTPException(404, "Knowledge base not found")

    added = 0
    for doc_id in payload.document_ids:
        # Check document exists and not already linked
        existing = await db.execute(
            select(KnowledgeBaseDocument).where(
                KnowledgeBaseDocument.knowledge_base_id == kb_id,
                KnowledgeBaseDocument.document_id == doc_id,
            )
        )
        if not existing.scalar_one_or_none():
            link = KnowledgeBaseDocument(knowledge_base_id=kb_id, document_id=doc_id)
            db.add(link)
            added += 1

    kb.document_count += added
    return {"added": added, "total": kb.document_count}
