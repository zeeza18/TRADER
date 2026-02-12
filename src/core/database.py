"""Database connection and session management."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, sessionmaker

from src.core.config import settings


# Sync engine (for migrations and simple operations)
def get_sync_engine():
    """Get synchronous database engine."""
    # Convert async URL to sync if needed
    url = settings.database_url
    if url.startswith("postgresql://"):
        sync_url = url
    else:
        sync_url = url.replace("postgresql+asyncpg://", "postgresql://")

    return create_engine(sync_url, echo=settings.debug, pool_pre_ping=True)


# Async engine (for main application)
def get_async_engine():
    """Get asynchronous database engine."""
    url = settings.database_url
    if "asyncpg" not in url:
        url = url.replace("postgresql://", "postgresql+asyncpg://")

    return create_async_engine(url, echo=settings.debug, pool_pre_ping=True)


# Session factories
sync_engine = get_sync_engine()
SyncSessionLocal = sessionmaker(bind=sync_engine, autocommit=False, autoflush=False)


def get_sync_session() -> Session:
    """Get a synchronous database session."""
    return SyncSessionLocal()


@asynccontextmanager
async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """Get an asynchronous database session."""
    async_engine = get_async_engine()
    async_session = async_sessionmaker(
        async_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
