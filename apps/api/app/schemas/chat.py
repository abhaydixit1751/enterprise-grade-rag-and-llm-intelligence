"""Chat and conversation schemas."""
from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatCompletionRequest(BaseModel):
    conversation_id: Optional[uuid.UUID] = None
    workspace_id: uuid.UUID
    knowledge_base_ids: List[uuid.UUID] = Field(default_factory=list)
    messages: List[ChatMessage]
    stream: bool = False
    llm_provider: Optional[str] = None
    llm_model: Optional[str] = None
    temperature: float = Field(default=0.1, ge=0.0, le=2.0)
    max_tokens: Optional[int] = Field(None, ge=1, le=16000)


class CitationResponse(BaseModel):
    document_id: uuid.UUID
    document_name: str
    chunk_id: Optional[uuid.UUID]
    relevance_score: Optional[float]
    page_number: Optional[int]
    excerpt: Optional[str]


class ChatCompletionResponse(BaseModel):
    conversation_id: uuid.UUID
    message_id: uuid.UUID
    content: str
    citations: List[CitationResponse] = Field(default_factory=list)
    tokens_used: Optional[int]
    cost_usd: Optional[float]
    latency_ms: Optional[int]
    agent_execution_id: Optional[uuid.UUID]


class ConversationSummary(BaseModel):
    id: uuid.UUID
    title: Optional[str]
    workspace_id: uuid.UUID
    message_count: int
    total_tokens: int
    total_cost_usd: float
    created_at: Any
    updated_at: Any

    model_config = {"from_attributes": True}


class ConversationDetail(ConversationSummary):
    messages: List["MessageDetail"] = Field(default_factory=list)


class MessageDetail(BaseModel):
    id: uuid.UUID
    role: str
    content: str
    tokens_used: Optional[int]
    cost_usd: Optional[float]
    latency_ms: Optional[int]
    citations: List[CitationResponse] = Field(default_factory=list)
    created_at: Any

    model_config = {"from_attributes": True}


class FeedbackRequest(BaseModel):
    message_id: uuid.UUID
    is_helpful: bool
