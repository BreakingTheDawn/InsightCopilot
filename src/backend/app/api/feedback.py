# ========================================
# Project Insight Copilot v0.2
# Feedback API 路由
# ========================================
# 实现用户反馈的 API 端点
# 提供提交用户对 AI 回答反馈的功能
# ========================================

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.chat_message import ChatMessage
from app.models.feedback import Feedback
from app.schemas.feedback import (
    FeedbackCreate,
    FeedbackResponse,
)

# 创建路由
router = APIRouter()


# ========================================
# POST /api/messages/{message_id}/feedback
# ========================================

@router.post(
    "/messages/{message_id}/feedback",
    response_model=FeedbackResponse,
    status_code=status.HTTP_201_CREATED,
    summary="提交用户反馈",
    description="提交用户对 AI 回答的反馈，包括是否有帮助、准确性评分、引用评分、疑似幻觉标记和备注"
)
async def create_feedback(
    message_id: str,
    feedback_data: FeedbackCreate,
    db: AsyncSession = Depends(get_db)
) -> Feedback:
    """
    提交用户对 AI 回答的反馈

    流程：
    1. 验证消息是否存在且是 AI 回答（assistant 角色）
    2. 检查该消息是否已有反馈（每条消息只能有一条反馈）
    3. 创建 Feedback 实例
    4. 保存到数据库
    5. 返回反馈详情

    参数：
    - message_id: AI 回答消息的唯一标识符
    - feedback_data: 反馈数据（包含 helpful, accuracy_score, citation_score, hallucination_flag, comment）

    返回：
    - FeedbackResponse: 反馈详情

    错误：
    - 404: 消息不存在
    - 400: 消息不是 AI 回答或已有反馈
    """
    # 1. 验证消息是否存在
    query = select(ChatMessage).where(ChatMessage.id == message_id)
    result = await db.execute(query)
    message = result.scalar_one_or_none()

    if message is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"消息不存在: {message_id}"
        )

    # 2. 验证消息是 AI 回答（assistant 角色）
    if message.role != "assistant":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="只能对 AI 回答（assistant 角色）提交反馈"
        )

    # 3. 检查该消息是否已有反馈
    existing_feedback_query = select(Feedback).where(Feedback.message_id == message_id)
    existing_result = await db.execute(existing_feedback_query)
    existing_feedback = existing_result.scalar_one_or_none()

    if existing_feedback is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该 AI 回答已有反馈，每条回答只能提交一次反馈"
        )

    # 4. 创建 Feedback 实例
    feedback = Feedback(
        message_id=message_id,
        helpful=feedback_data.helpful,
        accuracy_score=feedback_data.accuracy_score,
        citation_score=feedback_data.citation_score,
        hallucination_flag=feedback_data.hallucination_flag,
        comment=feedback_data.comment,
    )

    # 5. 保存到数据库
    db.add(feedback)
    await db.commit()
    await db.refresh(feedback)

    return feedback
