# ========================================
# Project Insight Copilot v0.2
# FastAPI 应用入口
# ========================================

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app.config import get_settings
from app.database import init_db, async_session_maker

# 导入所有数据模型，确保 Base.metadata 包含所有表定义
# 这样 init_db() 中的 create_all() 才能正确创建所有表
# 注意：必须在调用 init_db() 之前导入
from app.models.project import Project
from app.models.file_asset import FileAsset
from app.models.document_chunk import DocumentChunk
from app.models.material_health_report import MaterialHealthReport
from app.models.chat_session import ChatSession
from app.models.chat_message import ChatMessage
from app.models.agent_run import AgentRun
from app.models.feedback import Feedback

# 获取配置
settings = get_settings()

# 日志配置
logger = logging.getLogger(__name__)


# ========================================
# 任务恢复函数
# ========================================
async def _recover_pending_agent_runs() -> int:
    """
    恢复服务启动前未完成的 AgentRun 任务
    
    查找所有活跃状态的任务（pending, running, retrieving, generating, checking），
    重置状态为 pending 并重新提交执行。
    
    返回：
    - 恢复的任务数量
    """
    from app.services.agent_service import AgentService, recover_agent_runs
    
    logger.info("[Main] 开始恢复未完成的 AgentRun 任务...")
    
    async with async_session_maker() as db:
        # 定义执行任务的回调函数
        async def execute_task_callback(run_id: str):
            """
            执行任务的回调函数
            
            注意：由于服务启动时不在请求上下文中，
            我们直接创建后台任务来执行。
            """
            import asyncio
            
            async def run_task():
                async with async_session_maker() as db2:
                    service = AgentService(db2)
                    await service.execute_agent_task(run_id)
            
            # 创建后台任务（不等待）
            asyncio.create_task(run_task())
            logger.info(f"[Main] 任务已提交后台执行: {run_id}")
        
        # 恢复任务
        recovered_count = await recover_agent_runs(db, execute_task_callback)
        
        if recovered_count > 0:
            logger.info(f"[Main] 成功恢复 {recovered_count} 个任务")
        else:
            logger.info("[Main] 没有需要恢复的任务")
        
        return recovered_count


# ========================================
# 应用生命周期管理
# ========================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期管理
    - 启动时：初始化数据库、恢复未完成任务
    - 关闭时：清理资源
    """
    # 启动时执行
    logger.info("[Main] 应用启动中...")
    
    # 1. 初始化数据库
    logger.info("[Main] 初始化数据库...")
    await init_db()
    logger.info("[Main] 数据库初始化完成")
    
    # 2. 恢复未完成的 AgentRun 任务
    logger.info("[Main] 检查未完成的任务...")
    try:
        recovered = await _recover_pending_agent_runs()
        if recovered > 0:
            logger.info(f"[Main] 恢复了 {recovered} 个未完成的任务")
    except Exception as e:
        logger.error(f"[Main] 任务恢复失败: {str(e)}", exc_info=True)
    
    logger.info("[Main] 应用启动完成")
    
    yield
    
    # 关闭时执行（如果需要）
    logger.info("[Main] 应用关闭中...")


# ========================================
# 创建 FastAPI 应用
# ========================================
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI 驱动的项目洞察助手，帮助开发者快速理解陌生代码库",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ----------------------------------------
# 基础路由
# ----------------------------------------

@app.get("/", include_in_schema=False)
async def root():
    """
    根路径重定向到 API 文档
    """
    return RedirectResponse(url="/docs")


@app.get("/health")
async def health_check():
    """
    健康检查接口
    用于监控服务是否正常运行
    """
    return {
        "status": "healthy",
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }


# ----------------------------------------
# API 路由注册
# ----------------------------------------

# 第一阶段：项目管理
from app.api.projects import router as projects_router
app.include_router(
    projects_router,
    prefix="/api/projects",
    tags=["项目管理"]
)

# 第二阶段：文件管理
from app.api.files import router as files_router
app.include_router(
    files_router,
    prefix="/api",
    tags=["文件管理"]
)

# 语义检索接口
from app.api.search import router as search_router
app.include_router(
    search_router,
    prefix="/api",
    tags=["语义检索"]
)

# 第三阶段：健康度检查
from app.api.health_check import router as health_check_router
app.include_router(
    health_check_router,
    prefix="/api",
    tags=["健康度检查"]
)

# 第四阶段：RAG 问答
from app.api.chat import router as chat_router
app.include_router(
    chat_router,
    prefix="/api",
    tags=["AI 对话"]
)

# 第五阶段：Agent 异步任务
from app.api.agents import router as agents_router
app.include_router(
    agents_router,
    prefix="/api",
    tags=["Agent 异步任务"]
)

# 第六阶段：用户反馈
from app.api.feedback import router as feedback_router
app.include_router(
    feedback_router,
    prefix="/api",
    tags=["用户反馈"]
)

# 第七阶段：指标统计
from app.api.metrics import router as metrics_router
app.include_router(
    metrics_router,
    prefix="/api",
    tags=["指标统计"]
)
