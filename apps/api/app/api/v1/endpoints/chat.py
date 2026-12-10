"""Chat and streaming endpoints."""
from __future__ import annotations

import json
import time
import uuid
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import CurrentUser, DBSession
from app.models.conversation import Conversation, Message, MessageCitation, MessageRole
from app.schemas.chat import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    ConversationDetail,
    ConversationSummary,
    FeedbackRequest,
    MessageDetail,
    CitationResponse,
)
from app.services.rag_service import get_rag_service

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/completions", response_model=ChatCompletionResponse)
async def chat_completions(
    payload: ChatCompletionRequest,
    db: DBSession = None,
    current_user: CurrentUser = None,
):
    start_ms = int(time.time() * 1000)

    # Get or create conversation
    if payload.conversation_id:
        result = await db.execute(
            select(Conversation).where(Conversation.id == payload.conversation_id)
        )
        conv = result.scalar_one_or_none()
        if not conv:
            raise HTTPException(404, "Conversation not found")
    else:
        conv = Conversation(
            workspace_id=payload.workspace_id,
            user_id=current_user.id,
            knowledge_base_ids=[str(kb_id) for kb_id in payload.knowledge_base_ids],
            llm_provider=payload.llm_provider,
            llm_model=payload.llm_model,
        )
        db.add(conv)
        await db.flush()

    # Save user message
    user_msg_content = payload.messages[-1].content if payload.messages else ""
    user_msg = Message(
        conversation_id=conv.id,
        role=MessageRole.USER,
        content=user_msg_content,
    )
    db.add(user_msg)
    await db.flush()

    # Run RAG agent
    rag = get_rag_service()
    rag_result = await rag.query(
        query=user_msg_content,
        workspace_id=payload.workspace_id,
        knowledge_base_ids=payload.knowledge_base_ids,
        conversation_history=[{"role": m.role, "content": m.content} for m in payload.messages[:-1]],
        llm_provider=payload.llm_provider,
        llm_model=payload.llm_model,
        temperature=payload.temperature,
    )

    latency_ms = int(time.time() * 1000) - start_ms

    # Save assistant message
    assistant_msg = Message(
        conversation_id=conv.id,
        role=MessageRole.ASSISTANT,
        content=rag_result["answer"],
        tokens_used=rag_result.get("tokens_used"),
        cost_usd=rag_result.get("cost_usd"),
        latency_ms=latency_ms,
        agent_execution_id=rag_result.get("agent_execution_id"),
    )
    db.add(assistant_msg)
    await db.flush()

    # Save citations
    citations = []
    for chunk in rag_result.get("citations", []):
        citation = MessageCitation(
            message_id=assistant_msg.id,
            document_id=chunk["document_id"],
            chunk_id=chunk.get("chunk_id"),
            relevance_score=chunk.get("relevance_score"),
            page_number=chunk.get("page_number"),
            excerpt=chunk.get("excerpt"),
        )
        db.add(citation)
        citations.append(CitationResponse(
            document_id=chunk["document_id"],
            document_name=chunk.get("document_name", ""),
            chunk_id=chunk.get("chunk_id"),
            relevance_score=chunk.get("relevance_score"),
            page_number=chunk.get("page_number"),
            excerpt=chunk.get("excerpt"),
        ))

    # Update conversation stats
    conv.message_count += 2
    conv.total_tokens += rag_result.get("tokens_used", 0)
    conv.total_cost_usd += rag_result.get("cost_usd", 0.0)
    if not conv.title:
        conv.title = user_msg_content[:80]

    return ChatCompletionResponse(
        conversation_id=conv.id,
        message_id=assistant_msg.id,
        content=rag_result["answer"],
        citations=citations,
        tokens_used=rag_result.get("tokens_used"),
        cost_usd=rag_result.get("cost_usd"),
        latency_ms=latency_ms,
        agent_execution_id=rag_result.get("agent_execution_id"),
    )


@router.post("/stream")
async def chat_stream(
    payload: ChatCompletionRequest,
    db: DBSession = None,
    current_user: CurrentUser = None,
):
    """Server-Sent Events streaming endpoint."""
    rag = get_rag_service()
    user_query = payload.messages[-1].content if payload.messages else ""

    async def event_generator() -> AsyncGenerator[str, None]:
        async for chunk in rag.stream_query(
            query=user_query,
            workspace_id=payload.workspace_id,
            knowledge_base_ids=payload.knowledge_base_ids,
        ):
            yield f"data: {json.dumps(chunk)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get("/conversations", response_model=list[ConversationSummary])
async def list_conversations(
    workspace_id: uuid.UUID = Query(...),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: DBSession = None,
    current_user: CurrentUser = None,
):
    result = await db.execute(
        select(Conversation)
        .where(
            Conversation.workspace_id == workspace_id,
            Conversation.user_id == current_user.id,
            Conversation.deleted_at.is_(None),
        )
        .order_by(Conversation.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return result.scalars().all()


@router.get("/conversations/{conv_id}", response_model=ConversationDetail)
async def get_conversation(conv_id: uuid.UUID, db: DBSession = None, current_user: CurrentUser = None):
    result = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.messages).selectinload(Message.citations))
        .where(Conversation.id == conv_id, Conversation.deleted_at.is_(None))
    )
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(404, "Conversation not found")
    return conv


@router.delete("/conversations/{conv_id}", status_code=204)
async def delete_conversation(conv_id: uuid.UUID, db: DBSession = None, current_user: CurrentUser = None):
    result = await db.execute(select(Conversation).where(Conversation.id == conv_id))
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(404, "Conversation not found")
    conv.soft_delete()
    return None


@router.post("/conversations/{conv_id}/feedback")
async def message_feedback(
    conv_id: uuid.UUID,
    payload: FeedbackRequest,
    db: DBSession = None,
    current_user: CurrentUser = None,
):
    result = await db.execute(select(Message).where(Message.id == payload.message_id))
    msg = result.scalar_one_or_none()
    if not msg:
        raise HTTPException(404, "Message not found")
    msg.is_helpful = payload.is_helpful
    return {"detail": "Feedback recorded"}
