"""Analytics, UsageRecord, AuditLog, and Evaluation models."""
from __future__ import annotations

import uuid
from typing import Any, Dict, Optional

from sqlalchemy import Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDMixin


class UsageRecord(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "usage_records"

    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    workspace_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    llm_provider: Mapped[Optional[str]] = mapped_column(String(50))
    llm_model: Mapped[Optional[str]] = mapped_column(String(100))
    tokens_input: Mapped[int] = mapped_column(Integer, default=0)
    tokens_output: Mapped[int] = mapped_column(Integer, default=0)
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    latency_ms: Mapped[Optional[int]] = mapped_column(Integer)
    metadata_: Mapped[Optional[Dict[str, Any]]] = mapped_column("metadata", JSON)


class AuditLog(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "audit_logs"

    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    organization_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    resource_type: Mapped[Optional[str]] = mapped_column(String(100))
    resource_id: Mapped[Optional[str]] = mapped_column(String(255))
    ip_address: Mapped[Optional[str]] = mapped_column(String(45))
    user_agent: Mapped[Optional[str]] = mapped_column(Text)
    details: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    success: Mapped[bool] = mapped_column(default=True)


class EvaluationRun(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "evaluation_runs"

    workspace_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    knowledge_base_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("knowledge_bases.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="pending")
    dataset_size: Mapped[int] = mapped_column(Integer, default=0)
    faithfulness: Mapped[Optional[float]] = mapped_column(Float)
    answer_relevancy: Mapped[Optional[float]] = mapped_column(Float)
    context_precision: Mapped[Optional[float]] = mapped_column(Float)
    context_recall: Mapped[Optional[float]] = mapped_column(Float)
    answer_correctness: Mapped[Optional[float]] = mapped_column(Float)
    hallucination_rate: Mapped[Optional[float]] = mapped_column(Float)
    avg_latency_ms: Mapped[Optional[float]] = mapped_column(Float)
    avg_cost_usd: Mapped[Optional[float]] = mapped_column(Float)
    results: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)


from app.models.user import Organization, Workspace  # noqa: E402, F401
from app.models.document import KnowledgeBase  # noqa: E402, F401
