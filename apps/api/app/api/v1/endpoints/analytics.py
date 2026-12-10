"""Analytics and usage metrics endpoints."""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import CurrentUser, DBSession
from app.models.analytics import UsageRecord
from app.models.conversation import Conversation, Message, AgentExecution
from app.models.document import Document

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview")
async def get_overview(
    workspace_id: uuid.UUID = Query(...),
    db: DBSession = None,
    current_user: CurrentUser = None,
):
    # Document stats
    doc_count = (await db.execute(
        select(func.count(Document.id)).where(
            Document.workspace_id == workspace_id, Document.deleted_at.is_(None)
        )
    )).scalar_one()

    # Chunk stats (from documents)
    chunk_sum = (await db.execute(
        select(func.sum(Document.chunk_count)).where(
            Document.workspace_id == workspace_id, Document.deleted_at.is_(None)
        )
    )).scalar_one() or 0

    # Conversation stats
    conv_count = (await db.execute(
        select(func.count(Conversation.id)).where(
            Conversation.workspace_id == workspace_id, Conversation.deleted_at.is_(None)
        )
    )).scalar_one()

    # Token / cost stats
    usage = (await db.execute(
        select(
            func.sum(UsageRecord.tokens_input + UsageRecord.tokens_output),
            func.sum(UsageRecord.cost_usd),
            func.avg(UsageRecord.latency_ms),
        ).where(UsageRecord.workspace_id == workspace_id)
    )).one()

    total_tokens = usage[0] or 0
    total_cost = float(usage[1] or 0.0)
    avg_latency = float(usage[2] or 0.0)

    # Agent executions
    agent_count = (await db.execute(
        select(func.count(AgentExecution.id)).where(
            AgentExecution.workspace_id == workspace_id
        )
    )).scalar_one()

    return {
        "document_count": doc_count,
        "total_chunks": chunk_sum,
        "conversation_count": conv_count,
        "total_tokens": total_tokens,
        "total_cost_usd": round(total_cost, 4),
        "avg_latency_ms": round(avg_latency, 1),
        "agent_execution_count": agent_count,
    }


@router.get("/usage")
async def get_usage(
    workspace_id: uuid.UUID = Query(...),
    days: int = Query(default=30, ge=1, le=90),
    db: DBSession = None,
    current_user: CurrentUser = None,
):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    result = await db.execute(
        select(
            func.date_trunc("day", UsageRecord.created_at).label("day"),
            func.sum(UsageRecord.tokens_input + UsageRecord.tokens_output).label("tokens"),
            func.sum(UsageRecord.cost_usd).label("cost"),
            func.count(UsageRecord.id).label("requests"),
        )
        .where(UsageRecord.workspace_id == workspace_id, UsageRecord.created_at >= since)
        .group_by("day")
        .order_by("day")
    )
    rows = result.all()
    return [
        {"day": str(r.day), "tokens": int(r.tokens or 0), "cost": float(r.cost or 0), "requests": r.requests}
        for r in rows
    ]


@router.get("/retrieval")
async def get_retrieval_stats(
    workspace_id: uuid.UUID = Query(...),
    db: DBSession = None,
    current_user: CurrentUser = None,
):
    result = await db.execute(
        select(
            func.count(UsageRecord.id),
            func.avg(UsageRecord.latency_ms),
        )
        .where(
            UsageRecord.workspace_id == workspace_id,
            UsageRecord.event_type == "retrieval",
        )
    )
    row = result.one()
    return {"retrieval_count": row[0] or 0, "avg_latency_ms": float(row[1] or 0)}


@router.get("/latency")
async def get_latency_percentiles(
    workspace_id: uuid.UUID = Query(...),
    db: DBSession = None,
    current_user: CurrentUser = None,
):
    result = await db.execute(
        select(
            func.percentile_cont(0.50).within_group(UsageRecord.latency_ms).label("p50"),
            func.percentile_cont(0.90).within_group(UsageRecord.latency_ms).label("p90"),
            func.percentile_cont(0.99).within_group(UsageRecord.latency_ms).label("p99"),
        ).where(UsageRecord.workspace_id == workspace_id, UsageRecord.latency_ms.isnot(None))
    )
    row = result.one()
    return {"p50_ms": row.p50, "p90_ms": row.p90, "p99_ms": row.p99}


@router.get("/cost")
async def get_cost_breakdown(
    workspace_id: uuid.UUID = Query(...),
    days: int = Query(default=30, ge=1, le=90),
    db: DBSession = None,
    current_user: CurrentUser = None,
):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    result = await db.execute(
        select(
            UsageRecord.llm_provider,
            UsageRecord.llm_model,
            func.sum(UsageRecord.cost_usd).label("cost"),
            func.sum(UsageRecord.tokens_input + UsageRecord.tokens_output).label("tokens"),
        )
        .where(UsageRecord.workspace_id == workspace_id, UsageRecord.created_at >= since)
        .group_by(UsageRecord.llm_provider, UsageRecord.llm_model)
    )
    rows = result.all()
    return [
        {"provider": r.llm_provider, "model": r.llm_model, "cost_usd": float(r.cost or 0), "tokens": int(r.tokens or 0)}
        for r in rows
    ]
