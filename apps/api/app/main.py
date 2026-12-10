"""FastAPI application entrypoint."""
from __future__ import annotations

import sys
import os

# Allow importing from the ai/ directory at the monorepo root
_repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _repo_root not in sys.path:
    sys.path.insert(0, _repo_root)

from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import settings

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("startup", env=settings.APP_ENV)
    # Pre-warm embedding model (non-blocking)
    try:
        from app.services.embedding_service import get_embedding_service
        get_embedding_service()
    except Exception as e:
        logger.warning("embedding_prewarm_failed", error=str(e))
    yield
    logger.info("shutdown")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="Enterprise-grade Agentic RAG & Multimodal LLM Intelligence Platform",
        docs_url="/docs" if settings.APP_DEBUG else None,
        redoc_url="/redoc" if settings.APP_DEBUG else None,
        lifespan=lifespan,
    )

    # --- Middleware ---
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    if not settings.APP_DEBUG:
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=["*"])

    # --- Prometheus metrics ---
    try:
        from prometheus_fastapi_instrumentator import Instrumentator
        Instrumentator().instrument(app).expose(app, endpoint="/metrics")
    except ImportError:
        pass

    # --- Routers ---
    app.include_router(api_router)

    # --- Health endpoints ---
    @app.get("/health", tags=["System"])
    async def health():
        return {"status": "healthy", "version": settings.APP_VERSION}

    @app.get("/ready", tags=["System"])
    async def ready(request: Request):
        # Check DB connectivity
        try:
            from app.db.session import engine
            from sqlalchemy import text
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            return {"status": "ready"}
        except Exception as e:
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content={"status": "not ready", "detail": str(e)},
            )

    # --- Global error handler ---
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.error("unhandled_exception", path=str(request.url), error=str(exc))
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "An internal error occurred. Please try again."},
        )

    return app


app = create_app()
