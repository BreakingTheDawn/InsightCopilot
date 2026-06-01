# ========================================
# Project Insight Copilot v0.2
# Agent API 路由
# ========================================
# 实现异步 Agent 任务的 API 端点
# ========================================

import logging
from typing import Optional
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    BackgroundTasks,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db, async_session_maker
from app.models.project import Project
from app.models.agent_run import AgentRun, AgentType, AgentRunStatus
from app.schemas.agent_run import (
    AgentRunCreateRequest,
    AgentRunCreateResponse,
    AgentRunResponse,
)
from app.services.agent_service import (
    AgentService,
    create_agent_run,
    get_agent_run,
    PROGRESS_MESSAGES,
)

# ========================================
# 日志配置
# ========================================
logger = logging.getLogger(__name__)

# 创建路由
router = APIRouter()


# ========================================
# 辅助函数
# ========================================
async def _get_project_or_404(
    project_id: str,
    db: AsyncSession
) -> Project:
    """
    获取项目，如果不存在则返回 404
    
    参数：
    - project_id: 项目 ID
    - db: 数据库会话
    
    返回：
    - Project 实例
    
    异常：
    - HTTPException: 404 如果项目不存在或已删除
    """
    from sqlalchemy import select
    
    query = select(Project).where(
        Project.id == project_id,
        Project.status != "deleted"
    )
    result = await db.execute(query)
    project = result.scalar_one_or_none()
    
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"项目不存在或已删除: {project_id}"
        )
    
    return project


def _validate_agent_type(agent_type: str) -> str:
    """
    验证 Agent 类型是否有效
    
    参数：
    - agent_type: Agent 类型（URL 路径参数）
    
    返回：
    - 标准化的 Agent 类型
    
    异常：
    - HTTPException: 400 如果类型无效
    """
    # 支持的 Agent 类型映射（兼容 URL 中的短横线格式）
    type_mapping = {
        # 短横线格式 → 下划线格式
        "project-overview": AgentType.PROJECT_OVERVIEW,
        "question-roadmap": AgentType.QUESTION_ROADMAP,
        "risk-handover-check": AgentType.RISK_HANDOVER_CHECK,
        "call-chain": AgentType.CALL_CHAIN_ANALYSIS,
        "health-check": AgentType.MATERIAL_HEALTH_CHECK,
        # 直接支持下划线格式
        "project_overview": AgentType.PROJECT_OVERVIEW,
        "question_roadmap": AgentType.QUESTION_ROADMAP,
        "risk_handover_check": AgentType.RISK_HANDOVER_CHECK,
        "call_chain": AgentType.CALL_CHAIN_ANALYSIS,
        "call_chain_analysis": AgentType.CALL_CHAIN_ANALYSIS,
        "health_check": AgentType.MATERIAL_HEALTH_CHECK,
        "material_health_check": AgentType.MATERIAL_HEALTH_CHECK,
    }
    
    normalized_type = type_mapping.get(agent_type.lower())
    
    if normalized_type is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"无效的 Agent 类型: {agent_type}。支持的类型: {', '.join(AgentType.ALL_TYPES)}"
        )
    
    return normalized_type


# ========================================
# BackgroundTask 执行函数
# ========================================
async def _execute_agent_background(run_id: str) -> None:
    """
    在后台执行 Agent 任务
    
    注意：此函数在 BackgroundTask 中运行，需要创建新的数据库会话，
    因为请求结束后原会话已关闭。
    
    参数：
    - run_id: 任务 ID
    """
    logger.info(f"[AgentAPI] 开始后台执行任务: {run_id}")
    
    # 创建新的数据库会话
    async with async_session_maker() as db:
        try:
            from app.services.agent_service import AgentService
            
            service = AgentService(db)
            await service.execute_agent_task(run_id)
            
        except Exception as e:
            logger.error(
                f"[AgentAPI] 后台任务执行失败: {run_id}, 错误: {str(e)}",
                exc_info=True
            )
            # 尝试标记任务失败
            try:
                async with async_session_maker() as db2:
                    service2 = AgentService(db2)
                    await service2.mark_failed(run_id, f"后台执行异常: {str(e)}")
            except:
                pass


# ========================================
# POST /api/projects/{project_id}/agents/{agent_type}
# ========================================
@router.post(
    "/projects/{project_id}/agents/{agent_type}",
    response_model=AgentRunCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建 Agent 异步任务",
    description="创建一个新的 Agent 异步任务，立即返回 run_id，任务在后台执行"
)
async def create_agent_task(
    project_id: str,
    agent_type: str,
    background_tasks: BackgroundTasks,
    request: Optional[AgentRunCreateRequest] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    创建 Agent 异步任务
    
    流程：
    1. 验证项目是否存在
    2. 验证 Agent 类型是否有效
    3. 创建 AgentRun 记录（状态: pending）
    4. 启动 BackgroundTask
    5. 立即返回 run_id（不等待任务完成）
    
    参数：
    - project_id: 项目 ID
    - agent_type: Agent 类型（支持短横线或下划线格式）
    - request: 请求体（包含输入参数）
    - background_tasks: FastAPI BackgroundTasks
    
    返回：
    - AgentRunCreateResponse: 包含 run_id 和初始状态
    
    错误：
    - 404: 项目不存在
    - 400: Agent 类型无效
    """
    logger.info(
        f"[AgentAPI] 创建 Agent 任务，项目: {project_id}, "
        f"类型: {agent_type}"
    )
    
    # 1. 验证项目是否存在
    await _get_project_or_404(project_id, db)
    
    # 2. 验证 Agent 类型
    normalized_type = _validate_agent_type(agent_type)
    
    # 3. 获取输入参数
    input_data = request.input if request and request.input else None
    
    # 4. 创建 AgentRun 记录
    agent_run = await create_agent_run(
        db=db,
        project_id=project_id,
        agent_type=normalized_type,
        input_data=input_data,
    )
    
    # 5. 启动后台任务（不等待）
    # 注意：BackgroundTasks 在请求结束后执行
    background_tasks.add_task(_execute_agent_background, agent_run.id)
    
    logger.info(
        f"[AgentAPI] Agent 任务已创建，ID: {agent_run.id}, "
        f"后台任务已启动"
    )
    
    # 6. 返回响应（立即返回，不等待后台任务）
    # 返回实际的 pending 状态，与数据库保持一致
    # BackgroundTask 会很快将状态更新为 running
    return AgentRunCreateResponse(
        run_id=agent_run.id,
        status=AgentRunStatus.PENDING,
        progress_message=PROGRESS_MESSAGES[AgentRunStatus.PENDING]
    )


# ========================================
# GET /api/agent-runs/{run_id}
# ========================================
@router.get(
    "/agent-runs/{run_id}",
    response_model=AgentRunResponse,
    summary="查询 Agent 任务状态",
    description="根据 run_id 查询 Agent 任务的当前状态和结果，用于前端轮询"
)
async def get_agent_task_status(
    run_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    查询 Agent 任务状态
    
    用于前端轮询获取任务进度和结果。
    
    状态流转说明：
    - pending: 任务已创建，等待执行
    - running: 任务正在执行
    - retrieving: 正在检索资料
    - generating: 正在生成结果
    - checking: 正在执行 Guardrail 检查
    - completed: 任务已完成，output 字段有值
    - failed: 任务失败，error_message 字段有错误信息
    
    参数：
    - run_id: 任务 ID
    
    返回：
    - AgentRunResponse: 完整的任务信息
    
    错误：
    - 404: 任务不存在
    """
    logger.debug(f"[AgentAPI] 查询任务状态: {run_id}")
    
    # 1. 查询任务
    agent_run = await get_agent_run(db, run_id)
    
    if agent_run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"任务不存在: {run_id}"
        )
    
    # 2. 返回响应
    # 注意：Pydantic 的 from_attributes 会自动处理 ORM 模型到响应模型的转换
    return agent_run


# ========================================
# 便捷路由（别名）
# ========================================

# 项目全景地图
@router.post(
    "/projects/{project_id}/agents/overview",
    response_model=AgentRunCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建项目全景地图任务",
    description="创建项目全景地图分析任务（project_overview 的别名）",
    include_in_schema=False
)
async def create_overview_task(
    project_id: str,
    background_tasks: BackgroundTasks,
    request: Optional[AgentRunCreateRequest] = None,
    db: AsyncSession = Depends(get_db)
):
    return await create_agent_task(
        project_id=project_id,
        agent_type="project_overview",
        background_tasks=background_tasks,
        request=request,
        db=db
    )


# 追问路线
@router.post(
    "/projects/{project_id}/agents/question-roadmap",
    response_model=AgentRunCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建追问路线任务",
    description="创建追问路线分析任务（question_roadmap 的别名）",
    include_in_schema=False
)
async def create_question_roadmap_task(
    project_id: str,
    background_tasks: BackgroundTasks,
    request: Optional[AgentRunCreateRequest] = None,
    db: AsyncSession = Depends(get_db)
):
    return await create_agent_task(
        project_id=project_id,
        agent_type="question_roadmap",
        background_tasks=background_tasks,
        request=request,
        db=db
    )


# 风险与交接检查
@router.post(
    "/projects/{project_id}/agents/risk-handover-check",
    response_model=AgentRunCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建风险与交接检查任务",
    description="创建风险与交接检查任务（risk_handover_check 的别名）",
    include_in_schema=False
)
async def create_risk_handover_check_task(
    project_id: str,
    background_tasks: BackgroundTasks,
    request: Optional[AgentRunCreateRequest] = None,
    db: AsyncSession = Depends(get_db)
):
    return await create_agent_task(
        project_id=project_id,
        agent_type="risk_handover_check",
        background_tasks=background_tasks,
        request=request,
        db=db
    )


# 调用链分析
@router.post(
    "/projects/{project_id}/agents/call-chain",
    response_model=AgentRunCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建调用链分析任务",
    description="创建调用链分析任务（call_chain_analysis 的别名）",
    include_in_schema=False
)
async def create_call_chain_task(
    project_id: str,
    background_tasks: BackgroundTasks,
    request: Optional[AgentRunCreateRequest] = None,
    db: AsyncSession = Depends(get_db)
):
    return await create_agent_task(
        project_id=project_id,
        agent_type="call_chain_analysis",
        background_tasks=background_tasks,
        request=request,
        db=db
    )
