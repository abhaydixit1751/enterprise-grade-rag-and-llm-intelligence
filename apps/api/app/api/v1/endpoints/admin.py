"""Admin-only endpoints."""
from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import DBSession, require_roles
from app.models.user import User, Organization, UserRole
from app.models.analytics import AuditLog
from app.models.document import Document
from app.models.conversation import AgentExecution

SuperAdminDep = Depends(require_roles("SUPER_ADMIN", "ORGANIZATION_ADMIN"))

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[SuperAdminDep])


@router.get("/users")
async def list_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: DBSession = None,
):
    result = await db.execute(
        select(User).order_by(User.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    )
    users = result.scalars().all()
    return [
        {
            "id": str(u.id),
            "email": u.email,
            "full_name": u.full_name,
            "is_active": u.is_active,
            "is_verified": u.is_verified,
            "system_role": u.system_role.value,
            "created_at": str(u.created_at),
        }
        for u in users
    ]


@router.patch("/users/{user_id}/status")
async def toggle_user_status(user_id: uuid.UUID, is_active: bool, db: DBSession = None):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(404, "User not found")
    user.is_active = is_active
    return {"id": str(user.id), "is_active": user.is_active}


@router.get("/system/health")
async def system_health(db: DBSession = None):
    # Simple DB connectivity check
    try:
        await db.execute(select(func.now()))
        db_ok = True
    except Exception:
        db_ok = False
    return {
        "status": "healthy" if db_ok else "degraded",
        "database": "ok" if db_ok else "error",
    }


@router.get("/audit-logs")
async def list_audit_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: DBSession = None,
):
    result = await db.execute(
        select(AuditLog).order_by(AuditLog.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    )
    logs = result.scalars().all()
    return [
        {
            "id": str(log.id),
            "action": log.action,
            "resource_type": log.resource_type,
            "resource_id": log.resource_id,
            "ip_address": log.ip_address,
            "success": log.success,
            "created_at": str(log.created_at),
        }
        for log in logs
    ]


@router.get("/usage")
async def system_usage(db: DBSession = None):
    total_users = (await db.execute(select(func.count(User.id)))).scalar_one()
    total_docs = (await db.execute(select(func.count(Document.id)))).scalar_one()
    total_execs = (await db.execute(select(func.count(AgentExecution.id)))).scalar_one()
    return {
        "total_users": total_users,
        "total_documents": total_docs,
        "total_agent_executions": total_execs,
    }
