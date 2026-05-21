from collections.abc import AsyncIterator
from functools import lru_cache

from sqlalchemy.ext.asyncio import AsyncSession, AsyncEngine, async_sessionmaker, create_async_engine

from app.core.config import get_settings


@lru_cache
def _engine() -> AsyncEngine:
    return create_async_engine(get_settings().database_url, echo=False, pool_pre_ping=True)


@lru_cache
def _session_factory() -> async_sessionmaker:
    return async_sessionmaker(_engine(), class_=AsyncSession, expire_on_commit=False)


def AsyncSessionLocal() -> AsyncSession:  # type: ignore[return]
    return _session_factory()()


async def get_session() -> AsyncIterator[AsyncSession]:
    async with _session_factory()() as session:
        yield session

