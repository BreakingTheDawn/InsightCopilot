# ========================================
# Project Insight Copilot v0.2
# Chat API 路由
# ========================================
# 实现 AI 对话的 API 端点
# 本阶段实现：
# - 基础的会话和消息管理
# - 问题类型识别
# - 策略路由
# - RAG 上下文组装和基础回答生成
#
# RAG 流程：
# 1. 用户问题进入 Chat API
# 2. 文档理解类问题执行向量检索
# 3. 获取 TopK 片段
# 4. 判断证据是否充足
# 5. 组装 RAG Prompt
# 6. 调用大模型或 LLM 适配层
# 7. 保存 assistant ChatMessage
# 8. 返回结构化回答
# ========================================

from typing import Optional, List, Dict, Any
import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.models.project import Project
from app.models.chat_session import ChatSession
from app.models.chat_message import ChatMessage
from app.models.feedback import Feedback
from app.schemas.chat_session import (
    ChatSessionCreate,
    ChatSessionResponse,
    ChatSessionListResponse,
)
from app.schemas.chat_message import (
    ChatMessageCreate,
    ChatMessageResponse,
    ChatMessageListResponse,
    SendMessageResponse,
    RoutingDecision,
    BoundaryFlags,
)

# 导入问题类型识别和策略路由服务
from app.services.question_type_service import (
    QuestionType,
    QuestionTypeClassifier,
    classify_question,
)
from app.services.strategy_router import (
    ProcessingStrategy,
    StrategyRouter,
    RoutingResult,
    route_question,
)

# 导入 RAG 生成服务
from app.services.rag_generation_service import (
    RAGGenerationService,
    get_rag_service,
    RAGGenerationResult,
)

# 导入健康度检查服务，用于获取项目资料健康度评分
from app.services.health_check_service import get_latest_report

# 日志配置
logger = logging.getLogger(__name__)

# 创建路由
router = APIRouter()

# 初始化服务实例
_classifier = QuestionTypeClassifier()
_router = StrategyRouter()


# ========================================
# 辅助函数
# ========================================

async def _get_feedback_status_for_messages(
    message_ids: List[str],
    db: AsyncSession
) -> Dict[str, bool]:
    """
    批量查询消息是否已有反馈
    
    参数：
    - message_ids: 消息 ID 列表
    - db: 数据库会话
    
    返回：
    - Dict[str, bool]: 消息 ID 到是否有反馈的映射
    """
    if not message_ids:
        return {}
    
    query = select(Feedback.message_id).where(
        Feedback.message_id.in_(message_ids)
    )
    result = await db.execute(query)
    feedback_message_ids = set(row[0] for row in result.all())
    
    return {msg_id: msg_id in feedback_message_ids for msg_id in message_ids}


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
    query = select(Project).where(Project.id == project_id, Project.status != "deleted")
    result = await db.execute(query)
    project = result.scalar_one_or_none()
    
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"项目不存在或已删除: {project_id}"
        )
    
    return project


async def _get_session_or_404(
    session_id: str,
    db: AsyncSession
) -> ChatSession:
    """
    获取会话，如果不存在则返回 404
    
    参数：
    - session_id: 会话 ID
    - db: 数据库会话
    
    返回：
    - ChatSession 实例
    
    异常：
    - HTTPException: 404 如果会话不存在
    """
    query = select(ChatSession).where(ChatSession.id == session_id)
    result = await db.execute(query)
    chat_session = result.scalar_one_or_none()
    
    if chat_session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"会话不存在: {session_id}"
        )
    
    return chat_session


# ========================================
# POST /api/projects/{project_id}/chat/sessions
# ========================================

@router.post(
    "/projects/{project_id}/chat/sessions",
    response_model=ChatSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建对话会话",
    description="创建一个新的 AI 对话会话，每个会话属于一个项目"
)
async def create_chat_session(
    project_id: str,
    session_data: Optional[ChatSessionCreate] = None,
    db: AsyncSession = Depends(get_db)
) -> ChatSession:
    """
    创建新的对话会话
    
    流程：
    1. 验证项目是否存在
    2. 创建 ChatSession 实例
    3. 保存到数据库
    4. 返回会话详情
    
    参数：
    - project_id: 项目唯一标识符
    - session_data: 会话创建数据（可选，包含 title）
    
    返回：
    - ChatSessionResponse: 会话详情
    
    错误：
    - 404: 项目不存在
    """
    # 1. 验证项目是否存在
    await _get_project_or_404(project_id, db)
    
    # 2. 创建 ChatSession 实例
    # 如果没有提供 title，使用默认值 "新对话"
    title = session_data.title if session_data and session_data.title else "新对话"
    
    chat_session = ChatSession(
        project_id=project_id,
        title=title
    )
    
    # 3. 保存到数据库
    db.add(chat_session)
    await db.commit()
    await db.refresh(chat_session)
    
    return chat_session


# ========================================
# GET /api/projects/{project_id}/chat/sessions
# ========================================

@router.get(
    "/projects/{project_id}/chat/sessions",
    response_model=ChatSessionListResponse,
    summary="获取对话会话列表",
    description="获取项目下的所有对话会话列表，支持分页"
)
async def get_chat_sessions(
    project_id: str,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
) -> ChatSessionListResponse:
    """
    获取项目的会话列表
    
    参数：
    - project_id: 项目唯一标识符
    - skip: 跳过的数量（用于分页）
    - limit: 返回的最大数量（用于分页）
    
    返回：
    - ChatSessionListResponse: 会话列表和总数
    
    错误：
    - 404: 项目不存在
    """
    # 1. 验证项目是否存在
    await _get_project_or_404(project_id, db)
    
    # 2. 统计总数
    count_query = select(func.count()).where(ChatSession.project_id == project_id)
    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0
    
    # 3. 分页查询
    query = select(ChatSession).where(
        ChatSession.project_id == project_id
    ).order_by(
        ChatSession.updated_at.desc()
    ).offset(skip).limit(limit)
    
    result = await db.execute(query)
    sessions = result.scalars().all()
    
    return ChatSessionListResponse(
        sessions=list(sessions),
        total=total
    )


# ========================================
# GET /api/chat/sessions/{session_id}/messages
# ========================================

@router.get(
    "/chat/sessions/{session_id}/messages",
    response_model=ChatMessageListResponse,
    summary="获取会话消息列表",
    description="获取指定会话的所有消息列表，按创建时间升序排列"
)
async def get_chat_messages(
    session_id: str,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
) -> ChatMessageListResponse:
    """
    获取会话的消息列表
    
    参数：
    - session_id: 会话唯一标识符
    - skip: 跳过的数量（用于分页）
    - limit: 返回的最大数量（用于分页）
    
    返回：
    - ChatMessageListResponse: 消息列表和总数
    
    错误：
    - 404: 会话不存在
    """
    # 1. 验证会话是否存在
    await _get_session_or_404(session_id, db)
    
    # 2. 统计总数
    count_query = select(func.count()).where(ChatMessage.session_id == session_id)
    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0
    
    # 3. 分页查询（按创建时间升序）
    query = select(ChatMessage).where(
        ChatMessage.session_id == session_id
    ).order_by(
        ChatMessage.created_at.asc()
    ).offset(skip).limit(limit)
    
    result = await db.execute(query)
    messages = result.scalars().all()
    
    # 查询消息的反馈状态
    message_ids = [msg.id for msg in messages]
    feedback_status = await _get_feedback_status_for_messages(message_ids, db)
    
    # 转换为响应格式并添加 has_feedback 字段
    message_responses = []
    for msg in messages:
        msg_dict = ChatMessageResponse.model_validate(msg)
        msg_dict.has_feedback = feedback_status.get(msg.id, False)
        message_responses.append(msg_dict)
    
    return ChatMessageListResponse(
        messages=message_responses,
        total=total
    )


# ========================================
# GET /api/chat/sessions/{session_id}
# ========================================

@router.get(
    "/chat/sessions/{session_id}",
    response_model=ChatSessionResponse,
    summary="获取会话详情",
    description="获取指定会话的详细信息"
)
async def get_chat_session(
    session_id: str,
    db: AsyncSession = Depends(get_db)
) -> ChatSession:
    """
    获取会话详情
    
    参数：
    - session_id: 会话唯一标识符
    
    返回：
    - ChatSessionResponse: 会话详情
    
    错误：
    - 404: 会话不存在
    """
    return await _get_session_or_404(session_id, db)


# ========================================
# PATCH /api/chat/sessions/{session_id}
# ========================================

@router.patch(
    "/chat/sessions/{session_id}",
    response_model=ChatSessionResponse,
    summary="更新会话",
    description="更新会话的标题等信息"
)
async def update_chat_session(
    session_id: str,
    session_data: ChatSessionCreate,
    db: AsyncSession = Depends(get_db)
) -> ChatSession:
    """
    更新会话信息
    
    参数：
    - session_id: 会话唯一标识符
    - session_data: 要更新的字段（目前只支持 title）
    
    返回：
    - ChatSessionResponse: 更新后的会话详情
    
    错误：
    - 404: 会话不存在
    """
    # 1. 获取现有会话
    chat_session = await _get_session_or_404(session_id, db)
    
    # 2. 更新标题
    if session_data.title is not None:
        chat_session.title = session_data.title
    
    # 3. 保存更改
    await db.commit()
    await db.refresh(chat_session)
    
    return chat_session


# ========================================
# DELETE /api/chat/sessions/{session_id}
# ========================================

@router.delete(
    "/chat/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除会话",
    description="删除指定会话及其所有消息（级联删除）"
)
async def delete_chat_session(
    session_id: str,
    db: AsyncSession = Depends(get_db)
) -> None:
    """
    删除会话
    
    参数：
    - session_id: 会话唯一标识符
    
    错误：
    - 404: 会话不存在
    """
    # 1. 获取现有会话
    chat_session = await _get_session_or_404(session_id, db)
    
    # 2. 删除会话（消息会级联删除）
    await db.delete(chat_session)
    await db.commit()


# ========================================
# POST /api/chat/sessions/{session_id}/messages
# ========================================

@router.post(
    "/chat/sessions/{session_id}/messages",
    response_model=SendMessageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="发送消息并获取 AI 回答",
    description="发送用户消息，系统自动识别问题类型、执行 RAG 检索、生成结构化回答。回答包含：结论摘要、已确认信息、合理推断、资料不足或不确定点、建议追问。"
)
async def send_message(
    session_id: str,
    message_data: ChatMessageCreate,
    db: AsyncSession = Depends(get_db)
) -> SendMessageResponse:
    """
    发送用户消息并获取 AI 回答

    完整 RAG 流程：
    1. 验证会话是否存在
    2. 识别问题类型并路由到处理策略
    3. 保存用户消息（包含分类结果）
    4. 文档理解类问题执行向量检索
       - 获取 TopK 片段
       - 判断证据是否充足
    5. 组装 RAG Prompt（包含全局 System Prompt 和回答结构要求）
    6. 调用大模型或 LLM 适配层
    7. 保存 assistant ChatMessage
    8. 返回结构化回答

    回答结构必须包含：
    1. 结论摘要
    2. 已确认信息
    3. 合理推断
    4. 资料不足或不确定点
    5. 建议追问

    禁止：
    - 不要输出无引用的强结论
    - 不要编造项目细节
    - 不要处理调用链问题为确定链路

    参数：
    - session_id: 会话唯一标识符
    - message_data: 消息内容（用户问题）

    返回：
    - SendMessageResponse: 包含用户消息、路由决策和 AI 回答

    错误：
    - 404: 会话不存在

    边界情况处理：
    - 低置信度分类：降低回答置信度，显式告知用户
    - 多类型歧义：选择优先级高的策略，记录歧义点
    - 调用链类型：确保不使用纯向量检索硬做结论
    - 资料不足：显式说明无法提供高置信度回答
    """
    # 1. 验证会话是否存在
    chat_session = await _get_session_or_404(session_id, db)

    # 2. 识别问题类型并路由
    routing_result = _route_question_with_context(
        question=message_data.content,
        project_id=chat_session.project_id
    )

    # 3. 创建用户消息并保存到数据库
    user_message = ChatMessage(
        session_id=session_id,
        project_id=chat_session.project_id,
        role="user",
        content=message_data.content,
        # 问题类型识别结果
        question_type=routing_result.question_type.value,
        classification_confidence=routing_result.confidence,
        matched_keywords=routing_result.matched_keywords,
        # AI 回答相关字段（用户消息留空）
        citations=None,
        confidence_level=None,
        evidence_level=None,
        strategy=routing_result.strategy.value,
        token_usage=None,
        latency_ms=None,
    )

    db.add(user_message)
    await db.commit()
    await db.refresh(user_message)

    # 4. 构建路由决策响应
    routing_decision = RoutingDecision(
        question_type=routing_result.question_type.value,
        strategy=routing_result.strategy.value,
        confidence=routing_result.confidence,
        matched_keywords=routing_result.matched_keywords,
        classification_reasons=routing_result.classification_reasons,
        strategy_reasons=routing_result.strategy_reasons,
        boundary_flags=BoundaryFlags(
            is_ambiguous=routing_result.boundary_flags.get("is_ambiguous", False),
            is_low_confidence=routing_result.boundary_flags.get("is_low_confidence", False),
            needs_health_check=routing_result.boundary_flags.get("needs_health_check", False),
            needs_guardrail=routing_result.boundary_flags.get("needs_guardrail", False),
            needs_candidate_retrieval=routing_result.boundary_flags.get("needs_candidate_retrieval", False),
        )
    )

    # 5. 执行 RAG 生成（适用于 RAG 和 RAG_WITH_GUARDRAIL 策略）
    # 注意：调用链分析和健康检查策略本阶段暂不实现完整回答
    assistant_message_response = None

    use_rag_strategy = (
        routing_result.strategy == ProcessingStrategy.RAG or
        routing_result.strategy == ProcessingStrategy.RAG_WITH_GUARDRAIL or
        routing_result.strategy == ProcessingStrategy.GENERAL_FALLBACK
    )

    if use_rag_strategy:
        # 获取会话历史（最近 5 条消息）
        conversation_history = await _get_conversation_history(session_id, db)
        
        # 获取项目最新资料健康度报告（用于 Guardrail 检查）
        # 如果没有健康度报告，material_health_score 为 None，由 checker 保守处理
        health_report = await get_latest_report(db, chat_session.project_id)
        material_health_score = health_report.health_score if health_report else None
        
        # 记录健康度分数（用于调试）
        if material_health_score is not None:
            logger.info(f"项目资料健康度: {material_health_score}/100")
        else:
            logger.info("项目暂无健康度报告，Guardrail 将保守处理")

        # 执行 RAG 生成
        rag_service = get_rag_service()
        rag_result = await rag_service.generate_async(
            query=message_data.content,
            project_id=chat_session.project_id,
            conversation_history=conversation_history,
            temperature=0.3,
            max_tokens=3000,
            material_health_score=material_health_score,
        )

        # 6. 创建 AI 回答消息并保存到数据库
        # 准备 Guardrail 相关字段
        guardrail_check_result = rag_result.guardrail_check_result if rag_result.success else None
        downgrade_result = rag_result.downgrade_result if rag_result.success else None
        original_answer = rag_result.original_answer if rag_result.success else None
        needs_revision = rag_result.needs_revision if rag_result.success else False
        guardrail_issues = rag_result.guardrail_issues if rag_result.success else []
        
        assistant_message = ChatMessage(
            session_id=session_id,
            project_id=chat_session.project_id,
            role="assistant",
            content=rag_result.answer if rag_result.success else _build_error_answer(rag_result.error_message),
            # 问题类型识别相关字段（AI 消息留空）
            question_type=None,
            classification_confidence=None,
            matched_keywords=None,
            # AI 回答相关字段
            citations=rag_result.citations if rag_result.success else [],
            confidence_level=rag_result.confidence_level.value,
            evidence_level=rag_result.evidence_level.value,
            strategy=rag_result.strategy,
            token_usage=rag_result.token_usage,
            latency_ms=rag_result.latency_ms,
            # Guardrail 检查相关字段（新增）
            guardrail_check_result=guardrail_check_result,
            downgrade_result=downgrade_result,
            original_answer=original_answer,
            needs_revision=needs_revision,
            guardrail_issues=guardrail_issues,
        )

        db.add(assistant_message)
        await db.commit()
        await db.refresh(assistant_message)

        # 转换为响应格式
        assistant_message_response = ChatMessageResponse.model_validate(assistant_message)

    # 7. 返回完整响应（新创建的消息还没有反馈）
    user_msg_response = ChatMessageResponse.model_validate(user_message)
    user_msg_response.has_feedback = False
    
    if assistant_message_response is not None:
        assistant_message_response.has_feedback = False
    
    return SendMessageResponse(
        user_message=user_msg_response,
        routing_decision=routing_decision,
        assistant_message=assistant_message_response,
    )


# ========================================
# 内部辅助函数
# ========================================

def _route_question_with_context(
    question: str,
    project_id: str,
    conversation_history: Optional[List[Dict[str, Any]]] = None,
) -> RoutingResult:
    """
    带项目上下文的问题路由

    本函数封装了问题类型识别和策略路由的完整流程。

    参数：
    - question: 用户问题文本
    - project_id: 项目 ID（用于未来获取项目上下文）
    - conversation_history: 对话历史（可选）

    返回：
    - RoutingResult: 路由结果
    """
    # 未来可以根据 project_id 获取项目上下文：
    # - material_health_score: 资料健康度评分
    # - indexed_file_count: 已索引文件数量
    # - has_health_report: 是否有健康度报告

    project_context = None  # 本阶段暂不获取项目上下文

    # 调用策略路由器
    return _router.route(
        question=question,
        conversation_history=conversation_history,
        project_context=project_context,
    )


async def _get_conversation_history(
    session_id: str,
    db: AsyncSession,
    limit: int = 5,
) -> List[Dict[str, Any]]:
    """
    获取会话历史消息

    参数：
    - session_id: 会话 ID
    - db: 数据库会话
    - limit: 返回的最大消息数（默认 5 条最近消息）

    返回：
    - List[Dict]: 消息历史列表，每条包含 role 和 content
    """
    query = select(ChatMessage).where(
        ChatMessage.session_id == session_id
    ).order_by(
        ChatMessage.created_at.desc()
    ).limit(limit)

    result = await db.execute(query)
    messages = result.scalars().all()

    # 按时间升序排列（最新的在最后）
    history = []
    for msg in reversed(messages):
        history.append({
            "role": msg.role,
            "content": msg.content,
        })

    return history


def _build_error_answer(error_message: str) -> str:
    """
    构建错误情况下的结构化回答

    当 RAG 生成失败时，返回符合固定结构的错误回答。

    参数：
    - error_message: 错误信息

    返回：
    - str: 符合固定结构的回答文本
    """
    return f"""## 结论摘要
系统在处理您的问题时遇到错误。当前无法提供可靠回答。

## 已确认信息
- 问题已接收并进行问题类型识别
- 执行过程中遇到错误：{error_message}

## 合理推断
- 可能是 LLM 服务配置问题
- 可能是向量库访问问题
- 可能是网络连接问题

## 资料不足或不确定点
- 无法确认问题是否涉及项目资料
- 无法提供有依据的回答

## 建议追问
1. 请检查 LLM_API_KEY 环境变量配置
2. 请确认项目已上传并索引相关文档
3. 请稍后重试或联系技术支持
"""
