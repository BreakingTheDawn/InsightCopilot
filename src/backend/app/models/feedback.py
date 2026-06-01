# ========================================
# Project Insight Copilot v0.2
# Feedback 数据模型
# ========================================
# 定义用户对 AI 回答的反馈数据模型
# 用于收集用户对回答质量的评估
# ========================================

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import String, Text, DateTime, func, ForeignKey, Integer, Boolean, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Feedback(Base):
    """
    用户反馈数据模型
    用于存储用户对 AI 回答的反馈信息

    字段说明：
    - id: 反馈唯一标识符（UUID）
    - message_id: 关联的 AI 回答消息 ID
    - helpful: 是否有帮助
    - accuracy_score: 准确性评分（1-5）
    - citation_score: 引用评分（1-5）
    - hallucination_flag: 疑似幻觉标记（yes / no / unsure）
    - comment: 用户备注
    - created_at: 创建时间
    """

    __tablename__ = "feedbacks"

    # 表级约束：每条消息只能有一条反馈
    __table_args__ = (
        UniqueConstraint("message_id", name="uq_feedback_message_id"),
    )

    # 主键：使用 UUID 作为反馈标识符
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        comment="反馈唯一标识符"
    )

    # 外键：关联到 AI 回答消息
    message_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("chat_messages.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="关联的 AI 回答消息 ID"
    )

    # 是否有帮助
    helpful: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        comment="是否有帮助：true / false"
    )

    # 准确性评分（1-5）
    accuracy_score: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="准确性评分：1-5"
    )

    # 引用评分（1-5）
    citation_score: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="引用评分：1-5"
    )

    # 疑似幻觉标记
    # yes: 是，疑似幻觉
    # no: 否，没有幻觉
    # unsure: 不确定
    hallucination_flag: Mapped[Optional[str]] = mapped_column(
        String(10),
        nullable=True,
        comment="疑似幻觉标记：yes / no / unsure"
    )

    # 用户备注
    comment: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="用户备注"
    )

    # 创建时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        comment="创建时间"
    )

    def __repr__(self) -> str:
        return f"<Feedback(id={self.id}, message_id={self.message_id}, helpful={self.helpful})>"

    # 关系：关联到 ChatMessage 模型
    message: Mapped["ChatMessage"] = relationship(  # noqa: F821
        "ChatMessage"
    )

    def to_dict(self) -> dict:
        """
        将模型转换为字典格式
        用于 API 响应
        """
        return {
            "id": self.id,
            "message_id": self.message_id,
            "helpful": self.helpful,
            "accuracy_score": self.accuracy_score,
            "citation_score": self.citation_score,
            "hallucination_flag": self.hallucination_flag,
            "comment": self.comment,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
