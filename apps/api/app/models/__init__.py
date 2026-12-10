"""Model registry — import all models so Alembic can discover them."""
from app.models.user import User, Organization, OrganizationMembership, Workspace, APIKey, UserRole
from app.models.document import Document, DocumentChunk, KnowledgeBase, KnowledgeBaseDocument, DocumentStatus, DocumentType
from app.models.conversation import Conversation, Message, MessageCitation, AgentExecution, AgentStep, MessageRole, AgentExecutionStatus
from app.models.analytics import UsageRecord, AuditLog, EvaluationRun

__all__ = [
    "User", "Organization", "OrganizationMembership", "Workspace", "APIKey", "UserRole",
    "Document", "DocumentChunk", "KnowledgeBase", "KnowledgeBaseDocument", "DocumentStatus", "DocumentType",
    "Conversation", "Message", "MessageCitation", "AgentExecution", "AgentStep", "MessageRole", "AgentExecutionStatus",
    "UsageRecord", "AuditLog", "EvaluationRun",
]
