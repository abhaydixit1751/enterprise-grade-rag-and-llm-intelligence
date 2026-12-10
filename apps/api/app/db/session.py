"""Database session factory."""
from __future__ import annotations

from typing import AsyncGenerator, Optional

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine, AsyncEngine

from app.core.config import settings

_engine: Optional[AsyncEngine] = None
_AsyncSessionLocal: Optional[async_sessionmaker] = None


def _get_engine() -> AsyncEngine:
    global _engine, _AsyncSessionLocal
    if _engine is None:
        _engine = create_async_engine(
            settings.async_database_url,
            echo=settings.APP_DEBUG,
            pool_pre_ping=True,
            pool_size=10,
            max_overflow=20,
        )
        _AsyncSessionLocal = async_sessionmaker(
            bind=_engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )
    return _engine


# Expose engine and session factory as module-level accessors
def get_engine() -> AsyncEngine:
    return _get_engine()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    _get_engine()  # ensure initialized
    async with _AsyncSessionLocal() as session:  # type: ignore[misc]
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
