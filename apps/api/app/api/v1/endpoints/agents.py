"""Agent execution endpoints."""
from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.deps import CurrentUser, DBSession
from app.models.conversation import AgentExecution, AgentStep

router = APIRouter(prefix="/agents", tags=["Agents"])


@router.get("/executions", response_model=list)
async def list_executions(
    workspace_id: uuid.UUID = Query(...),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: DBSession = None,
    current_user: CurrentUser = None,
):
    result = await db.execute(
        select(AgentExecution)
        .where(AgentExecution.workspace_id == workspace_id)
        .order_by(AgentExecution.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    execs = result.scalars().all()
    return [
        {
            "id": str(e.id),
            "query": e.query,
            "status": e.status.value,
            "duration_ms": e.duration_ms,
            "total_tokens": e.total_tokens,
            "total_cost_usd": e.total_cost_usd,
            "llm_provider": e.llm_provider,
            "llm_model": e.llm_model,
            "created_at": str(e.created_at),
        }
        for e in execs
    ]


@router.get("/executions/{execution_id}")
async def get_execution(
    execution_id: uuid.UUID,
    db: DBSession = None,
    current_user: CurrentUser = None,
):
    result = await db.execute(
        select(AgentExecution)
        .options(selectinload(AgentExecution.steps))
        .where(AgentExecution.id == execution_id)
    )
    execution = result.scalar_one_or_none()
    if not execution:
        raise HTTPException(404, "Execution not found")

    return {
        "id": str(execution.id),
        "query": execution.query,
        "status": execution.status.value,
        "final_answer": execution.final_answer,
        "duration_ms": execution.duration_ms,
        "total_tokens": execution.total_tokens,
        "total_cost_usd": execution.total_cost_usd,
        "llm_provider": execution.llm_provider,
        "llm_model": execution.llm_model,
        "error_message": execution.error_message,
        "created_at": str(execution.created_at),
        "steps": [
            {
                "step_index": s.step_index,
                "node_name": s.node_name,
                "input_summary": str(s.input_data)[:200] if s.input_data else None,
                "output_summary": str(s.output_data)[:200] if s.output_data else None,
                "duration_ms": s.duration_ms,
                "tokens_used": s.tokens_used,
                "error": s.error,
            }
            for s in execution.steps
        ],
    }
