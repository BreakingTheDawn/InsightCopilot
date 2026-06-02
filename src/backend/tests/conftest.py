"""
Shared backend API test infrastructure.

Each test receives an isolated in-memory database so API requests never fall
through to the developer database when a test-specific mock is incomplete.
"""

import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


# ========================================
# Test database isolation
# ========================================
@pytest_asyncio.fixture(autouse=True)
async def isolated_test_database():
    """Provide a fresh SQLite database and FastAPI dependency override per test."""
    test_engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    test_session_maker = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    # Importing app.main above registers every model on Base.metadata.
    async with test_engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async def override_get_db():
        async with test_session_maker() as session:
            yield session

    original_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_get_db

    try:
        yield
    finally:
        app.dependency_overrides = original_overrides
        await test_engine.dispose()
