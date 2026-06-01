# ========================================
# Project Insight Copilot v0.2
# 数据库配置
# ========================================
# 使用 SQLAlchemy 2.0 + 异步模式
# ========================================

import os
from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import get_settings


def _ensure_data_dir(database_url: str) -> None:
    """
    确保数据库目录存在
    - 对于 SQLite 数据库，自动创建存储目录
    - 其他数据库类型不做处理
    """
    # 处理 SQLite URL 格式：sqlite+aiosqlite:///./data/insight_copilot.db
    if "sqlite" in database_url:
        # 提取文件路径部分
        # 格式：sqlite+aiosqlite:///path/to/db.db 或 sqlite:///path/to/db.db
        # 需要移除 sqlite+aiosqlite:/// 或 sqlite:/// 前缀
        path = database_url
        # 移除驱动前缀
        for prefix in ["sqlite+aiosqlite:///", "sqlite:///"]:
            if path.startswith(prefix):
                path = path[len(prefix):]
                break
        
        # 获取目录路径
        dir_path = os.path.dirname(path)
        if dir_path and not os.path.exists(dir_path):
            # 递归创建目录
            os.makedirs(dir_path, exist_ok=True)


# 获取配置
settings = get_settings()

# 确保数据库目录存在（对于 SQLite）
_ensure_data_dir(settings.DATABASE_URL)

# 创建异步数据库引擎
# SQLite 异步需要 aiosqlite 驱动，URL 格式：sqlite+aiosqlite:///
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {},
)

# 创建异步会话工厂
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """
    所有数据模型的基类
    """
    pass


async def init_db() -> None:
    """
    初始化数据库
    - 创建所有表
    - 在应用启动时调用
    """
    async with engine.begin() as conn:
        # 创建所有表（如果不存在）
        await conn.run_sync(Base.metadata.create_all)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    获取数据库会话
    用于 FastAPI 依赖注入
    """
    async with async_session_maker() as session:
        try:
            yield session
        finally:
            await session.close()
