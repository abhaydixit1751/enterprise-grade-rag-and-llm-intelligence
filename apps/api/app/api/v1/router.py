"""API v1 router — registers all endpoint modules."""
from fastapi import APIRouter

from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.documents import router as documents_router
from app.api.v1.endpoints.knowledge_bases import router as kb_router
from app.api.v1.endpoints.chat import router as chat_router
from app.api.v1.endpoints.agents import router as agents_router
from app.api.v1.endpoints.analytics import router as analytics_router
from app.api.v1.endpoints.admin import router as admin_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth_router)
api_router.include_router(documents_router)
api_router.include_router(kb_router)
api_router.include_router(chat_router)
api_router.include_router(agents_router)
api_router.include_router(analytics_router)
api_router.include_router(admin_router)
