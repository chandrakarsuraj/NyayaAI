"""Async SQLAlchemy engine and request-scoped session lifecycle."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import HTTPException, Request
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
)
from sqlalchemy.ext.asyncio import (
    create_async_engine as _create_async_engine,
)

from database.database import get_database_url


def create_application_engine() -> AsyncEngine:
    """Create the application ORM engine using the shared DB configuration."""
    database_url = get_database_url().replace(
        "postgresql://", "postgresql+asyncpg://", 1
    )
    return _create_async_engine(database_url, pool_pre_ping=True)


@asynccontextmanager
async def sqlalchemy_lifespan(app) -> AsyncIterator[None]:
    """Keep one SQLAlchemy pool alive for the FastAPI application lifetime."""
    engine = create_application_engine()
    app.state.sqlalchemy_engine = engine
    app.state.db_session_factory = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    try:
        yield
    finally:
        await engine.dispose()


async def get_db_session(request: Request) -> AsyncIterator[AsyncSession]:
    """Yield a request-scoped SQLAlchemy session from the application pool."""
    session_factory = getattr(request.app.state, "db_session_factory", None)
    if session_factory is None:
        raise HTTPException(status_code=503, detail="Database is not available")

    async with session_factory() as session:
        yield session
