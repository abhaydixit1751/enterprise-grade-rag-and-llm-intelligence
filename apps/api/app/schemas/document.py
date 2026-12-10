"""Document and KnowledgeBase schemas."""
from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.models.document import DocumentStatus, DocumentType


class DocumentResponse(BaseModel):
    id: uuid.UUID
    name: str
    original_filename: str
    file_type: DocumentType
    file_size: int
    status: DocumentStatus
    error_message: Optional[str]
    page_count: Optional[int]
    chunk_count: int
    has_ocr: bool
    ocr_confidence: Optional[float]
    workspace_id: uuid.UUID
    created_at: Any
    updated_at: Any

    model_config = {"from_attributes": True}


class DocumentListResponse(BaseModel):
    items: List[DocumentResponse]
    total: int
    page: int
    page_size: int


class KnowledgeBaseCreate(BaseModel):
    name: str = Field(max_length=255)
    description: Optional[str] = None
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    chunk_size: int = Field(default=512, ge=64, le=4096)
    chunk_overlap: int = Field(default=64, ge=0, le=512)
    top_k: int = Field(default=10, ge=1, le=100)
    similarity_threshold: float = Field(default=0.5, ge=0.0, le=1.0)
    enable_reranking: bool = True
    rerank_top_k: int = Field(default=5, ge=1, le=50)
    hybrid_alpha: float = Field(default=0.5, ge=0.0, le=1.0)


class KnowledgeBaseUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    chunk_size: Optional[int] = Field(None, ge=64, le=4096)
    chunk_overlap: Optional[int] = Field(None, ge=0, le=512)
    top_k: Optional[int] = Field(None, ge=1, le=100)
    similarity_threshold: Optional[float] = Field(None, ge=0.0, le=1.0)
    enable_reranking: Optional[bool] = None
    rerank_top_k: Optional[int] = Field(None, ge=1, le=50)
    hybrid_alpha: Optional[float] = Field(None, ge=0.0, le=1.0)


class KnowledgeBaseResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: Optional[str]
    workspace_id: uuid.UUID
    embedding_model: str
    chunk_size: int
    chunk_overlap: int
    top_k: int
    similarity_threshold: float
    enable_reranking: bool
    rerank_top_k: int
    hybrid_alpha: float
    is_active: bool
    document_count: int
    created_at: Any
    updated_at: Any

    model_config = {"from_attributes": True}


class AddDocumentsToKBRequest(BaseModel):
    document_ids: List[uuid.UUID]
