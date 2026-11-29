import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from app.db.base import Base
from app.db.session import engine as app_engine
from app.core.config import settings


@pytest_asyncio.fixture
async def db_session():
    async with app_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session_maker() as session:
        yield session

    async with app_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


from app.db.session import async_session_maker