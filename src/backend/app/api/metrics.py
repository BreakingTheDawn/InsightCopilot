# ========================================
# Project Insight Copilot v0.2
# Metrics API 路由
# ========================================
# 实现项目指标统计的 API 端点
# 提供获取项目效果指标的功能
# ========================================

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func

from app.database import get_db
from app.models.project import Project
from app.models.feedback import Feedback
from app.models.chat_message import ChatMessage
from app.services.metrics_service import MetricsService
from app.schemas.metrics import (
    ProjectMetricsResponse,
    LowQualityAnswerListResponse,
    LowQualityAnswerItem,
    HallucinationAnswerListResponse,
    HallucinationAnswerItem,
    LowCitationAnswerListResponse,
    LowCitationAnswerItem,
)

# 创建路由
router = APIRouter()

# ========================================
# 辅助函数
# ========================================

def get_answer_summary(content: str, max_length: int = 100) -> str:
    """
    获取回答内容摘要
    """
    if len(content) <= max_length:
        return content
    return content[:max_length] + "..."


async def _get_project_or_404(
    project_id: str,
    db: AsyncSession
) -> Project:
    """
    获取项目，如果不存在则返回 404
    """
    query = select(Project).where(Project.id == project_id, Project.status != "deleted")
    result = await db.execute(query)
    project = result.scalar_one_or_none()
    
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"项目不存在或已删除: {project_id}"
        )
    
    return project


# ========================================
# GET /api/projects/{project_id}/metrics
# ========================================

@router.get(
    "/projects/{project_id}/metrics",
    response_model=ProjectMetricsResponse,
    status_code=status.HTTP_200_OK,
    summary="获取项目效果指标",
    description="获取项目的基础指标统计，包括回答准确率、引用命中率、幻觉标记率、用户采纳率、平均响应时延、平均 Agent 耗时和平均资料健康度"
)
async def get_project_metrics(
    project_id: str,
    db: AsyncSession = Depends(get_db)
) -> ProjectMetricsResponse:
    """
    获取项目效果指标

    流程：
    1. 验证项目是否存在
    2. 调用 MetricsService 计算所有指标
    3. 返回指标统计结果

    参数：
    - project_id: 项目 ID

    返回：
    - ProjectMetricsResponse: 项目指标统计结果，包含所有 7 项基础指标

    错误：
    - 404: 项目不存在
    """
    # 1. 验证项目是否存在
    query = select(Project).where(Project.id == project_id)
    result = await db.execute(query)
    project = result.scalar_one_or_none()

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"项目不存在: {project_id}"
        )

    # 2. 调用 MetricsService 计算所有指标
    metrics_service = MetricsService(db)
    metrics = await metrics_service.calculate_project_metrics(project_id)

    # 3. 返回指标统计结果
    return metrics


# ========================================
# GET /api/projects/{project_id}/metrics/low-quality-answers
# ========================================

@router.get(
    "/projects/{project_id}/metrics/low-quality-answers",
    response_model=LowQualityAnswerListResponse,
    status_code=status.HTTP_200_OK,
    summary="获取低质量回答列表",
    description="获取准确性评分 < 4 的回答列表，用于质量分析和改进"
)
async def get_low_quality_answers(
    project_id: str,
    offset: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db)
) -> LowQualityAnswerListResponse:
    """
    获取低质量回答列表
    
    筛选条件：准确性评分 < 4 的回答
    """
    # 1. 验证项目是否存在
    await _get_project_or_404(project_id, db)
    
    # 2. 查询符合条件的总数
    count_query = (
        select(func.count())
        .select_from(Feedback)
        .join(ChatMessage, Feedback.message_id == ChatMessage.id)
        .where(
            and_(
                ChatMessage.project_id == project_id,
                Feedback.accuracy_score.isnot(None),
                Feedback.accuracy_score < 4
            )
        )
    )
    count_result = await db.execute(count_query)
    total = count_result.scalar_one() or 0
    
    # 3. 查询低质量回答（准确性评分 < 4）
    query = (
        select(
            Feedback,
            ChatMessage.content.label("answer_content"),
            ChatMessage.session_id,
            ChatMessage.created_at
        )
        .join(ChatMessage, Feedback.message_id == ChatMessage.id)
        .where(
            and_(
                ChatMessage.project_id == project_id,
                Feedback.accuracy_score.isnot(None),
                Feedback.accuracy_score < 4
            )
        )
        .order_by(ChatMessage.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    
    result = await db.execute(query)
    rows = result.all()
    
    # 3. 批量查询所有相关的用户问题（解决 N+1 问题）
    # 收集所有 session_id 和对应的回答创建时间
    session_info = {}
    for row in rows:
        if row.session_id not in session_info:
            session_info[row.session_id] = []
        session_info[row.session_id].append(row.created_at)
    
    # 批量查询所有相关会话中的用户消息
    if session_info:
        # 构建 OR 条件：所有涉及的 session_id
        session_ids = list(session_info.keys())
        user_query = (
            select(ChatMessage)
            .where(
                and_(
                    ChatMessage.session_id.in_(session_ids),
                    ChatMessage.role == "user"
                )
            )
            .order_by(ChatMessage.session_id, ChatMessage.created_at.desc())
        )
        user_result = await db.execute(user_query)
        user_messages = user_result.scalars().all()
        
        # 建立 session_id -> 用户消息列表的映射
        user_messages_by_session: dict[str, list] = {}
        for msg in user_messages:
            if msg.session_id not in user_messages_by_session:
                user_messages_by_session[msg.session_id] = []
            user_messages_by_session[msg.session_id].append(msg)
    else:
        user_messages_by_session = {}
    
    # 4. 构建响应
    items = []
    for row in rows:
        # 从预查询的用户消息中找到对应时间点之前的最新用户消息
        question = "未知问题"
        if row.session_id in user_messages_by_session:
            session_user_messages = user_messages_by_session[row.session_id]
            # 找到创建时间 <= 回答创建时间的最新用户消息
            for user_msg in session_user_messages:
                if user_msg.created_at <= row.created_at:
                    question = user_msg.content
                    break
        
        items.append(
            LowQualityAnswerItem(
                message_id=row.Feedback.message_id,
                session_id=row.session_id,
                question=question,
                answer_summary=get_answer_summary(row.answer_content),
                accuracy_score=row.Feedback.accuracy_score,
                created_at=row.created_at
            )
        )
    
    return LowQualityAnswerListResponse(
        items=items,
        total=total
    )


# ========================================
# GET /api/projects/{project_id}/metrics/hallucination-answers
# ========================================

@router.get(
    "/projects/{project_id}/metrics/hallucination-answers",
    response_model=HallucinationAnswerListResponse,
    status_code=status.HTTP_200_OK,
    summary="获取疑似幻觉回答列表",
    description="获取被标记为疑似幻觉的回答列表（hallucination_flag = \"yes\"）"
)
async def get_hallucination_answers(
    project_id: str,
    offset: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db)
) -> HallucinationAnswerListResponse:
    """
    获取疑似幻觉回答列表
    
    筛选条件：hallucination_flag = "yes" 的回答
    """
    # 1. 验证项目是否存在
    await _get_project_or_404(project_id, db)
    
    # 2. 查询符合条件的总数
    count_query = (
        select(func.count())
        .select_from(Feedback)
        .join(ChatMessage, Feedback.message_id == ChatMessage.id)
        .where(
            and_(
                ChatMessage.project_id == project_id,
                Feedback.hallucination_flag == "yes"
            )
        )
    )
    count_result = await db.execute(count_query)
    total = count_result.scalar_one() or 0
    
    # 3. 查询疑似幻觉回答
    query = (
        select(
            Feedback,
            ChatMessage.content.label("answer_content"),
            ChatMessage.session_id,
            ChatMessage.created_at
        )
        .join(ChatMessage, Feedback.message_id == ChatMessage.id)
        .where(
            and_(
                ChatMessage.project_id == project_id,
                Feedback.hallucination_flag == "yes"
            )
        )
        .order_by(ChatMessage.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    
    result = await db.execute(query)
    rows = result.all()
    
    # 3. 批量查询所有相关的用户问题（解决 N+1 问题）
    session_info = {}
    for row in rows:
        if row.session_id not in session_info:
            session_info[row.session_id] = []
        session_info[row.session_id].append(row.created_at)
    
    if session_info:
        session_ids = list(session_info.keys())
        user_query = (
            select(ChatMessage)
            .where(
                and_(
                    ChatMessage.session_id.in_(session_ids),
                    ChatMessage.role == "user"
                )
            )
            .order_by(ChatMessage.session_id, ChatMessage.created_at.desc())
        )
        user_result = await db.execute(user_query)
        user_messages = user_result.scalars().all()
        
        user_messages_by_session: dict[str, list] = {}
        for msg in user_messages:
            if msg.session_id not in user_messages_by_session:
                user_messages_by_session[msg.session_id] = []
            user_messages_by_session[msg.session_id].append(msg)
    else:
        user_messages_by_session = {}
    
    # 4. 构建响应
    items = []
    for row in rows:
        question = "未知问题"
        if row.session_id in user_messages_by_session:
            session_user_messages = user_messages_by_session[row.session_id]
            for user_msg in session_user_messages:
                if user_msg.created_at <= row.created_at:
                    question = user_msg.content
                    break
        
        items.append(
            HallucinationAnswerItem(
                message_id=row.Feedback.message_id,
                session_id=row.session_id,
                question=question,
                answer_summary=get_answer_summary(row.answer_content),
                comment=row.Feedback.comment,
                created_at=row.created_at
            )
        )
    
    return HallucinationAnswerListResponse(
        items=items,
        total=total
    )


# ========================================
# GET /api/projects/{project_id}/metrics/low-citation-answers
# ========================================

@router.get(
    "/projects/{project_id}/metrics/low-citation-answers",
    response_model=LowCitationAnswerListResponse,
    status_code=status.HTTP_200_OK,
    summary="获取低引用评分回答列表",
    description="获取引用评分 < 4 的回答列表，用于改进引用质量"
)
async def get_low_citation_answers(
    project_id: str,
    offset: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db)
) -> LowCitationAnswerListResponse:
    """
    获取低引用评分回答列表
    
    筛选条件：引用评分 < 4 的回答
    """
    # 1. 验证项目是否存在
    await _get_project_or_404(project_id, db)
    
    # 2. 查询符合条件的总数
    count_query = (
        select(func.count())
        .select_from(Feedback)
        .join(ChatMessage, Feedback.message_id == ChatMessage.id)
        .where(
            and_(
                ChatMessage.project_id == project_id,
                Feedback.citation_score.isnot(None),
                Feedback.citation_score < 4
            )
        )
    )
    count_result = await db.execute(count_query)
    total = count_result.scalar_one() or 0
    
    # 3. 查询低引用评分回答
    query = (
        select(
            Feedback,
            ChatMessage.content.label("answer_content"),
            ChatMessage.session_id,
            ChatMessage.created_at
        )
        .join(ChatMessage, Feedback.message_id == ChatMessage.id)
        .where(
            and_(
                ChatMessage.project_id == project_id,
                Feedback.citation_score.isnot(None),
                Feedback.citation_score < 4
            )
        )
        .order_by(ChatMessage.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    
    result = await db.execute(query)
    rows = result.all()
    
    # 4. 批量查询所有相关的用户问题（解决 N+1 问题）
    session_info = {}
    for row in rows:
        if row.session_id not in session_info:
            session_info[row.session_id] = []
        session_info[row.session_id].append(row.created_at)
    
    if session_info:
        session_ids = list(session_info.keys())
        user_query = (
            select(ChatMessage)
            .where(
                and_(
                    ChatMessage.session_id.in_(session_ids),
                    ChatMessage.role == "user"
                )
            )
            .order_by(ChatMessage.session_id, ChatMessage.created_at.desc())
        )
        user_result = await db.execute(user_query)
        user_messages = user_result.scalars().all()
        
        user_messages_by_session: dict[str, list] = {}
        for msg in user_messages:
            if msg.session_id not in user_messages_by_session:
                user_messages_by_session[msg.session_id] = []
            user_messages_by_session[msg.session_id].append(msg)
    else:
        user_messages_by_session = {}
    
    # 4. 构建响应
    items = []
    for row in rows:
        question = "未知问题"
        if row.session_id in user_messages_by_session:
            session_user_messages = user_messages_by_session[row.session_id]
            for user_msg in session_user_messages:
                if user_msg.created_at <= row.created_at:
                    question = user_msg.content
                    break
        
        items.append(
            LowCitationAnswerItem(
                message_id=row.Feedback.message_id,
                session_id=row.session_id,
                question=question,
                answer_summary=get_answer_summary(row.answer_content),
                citation_score=row.Feedback.citation_score,
                created_at=row.created_at
            )
        )
    
    return LowCitationAnswerListResponse(
        items=items,
        total=total
    )
