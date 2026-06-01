# ========================================
# Project Insight Copilot v0.2
# ChatSession 数据模型
# ========================================
# 定义 AI 对话会话的数据模型
# 每个会话属于一个项目，包含多条消息
# ========================================

import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List

from sqlalchemy import String, Text, DateTime, func, ForeignKey
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ChatSession(Base):
    """
    AI 对话会话数据模型
    用于管理用户与 AI 的对话会话，每个会话属于一个项目
    
    字段说明：
    - id: 会话唯一标识符（UUID）
    - project_id: 所属项目 ID
    - title: 会话标题（通常是第一条用户消息的摘要）
    - created_at: 创建时间
    - updated_at: 更新时间（最后一条消息时间）
    """
    
    __tablename__ = "chat_sessions"
    
    # 主键：使用 UUID 作为会话标识符
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        comment="会话唯一标识符"
    )
    
    # 外键：关联到项目
    project_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="所属项目 ID"
    )
    
    # 会话标题
    # 通常是第一条用户消息的前 50 个字符
    title: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="会话标题"
    )
    
    # 创建时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        comment="创建时间"
    )
    
    # 更新时间
    # 每次添加新消息时更新
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
        comment="更新时间"
    )
    
    def __repr__(self) -> str:
        return f"<ChatSession(id={self.id}, project_id={self.project_id}, title={self.title})>"
    
    # 关系：关联到 ChatMessage 模型
    # 用于通过会话查询关联的消息列表
    messages: Mapped[list["ChatMessage"]] = relationship(  # noqa: F821
        "ChatMessage",
        back_populates="session",
        lazy="select",
        cascade="all, delete-orphan",
        order_by="ChatMessage.created_at.asc()"
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """
        将模型转换为字典格式
        用于 API 响应
        """
        return {
            "id": self.id,
            "project_id": self.project_id,
            "title": self.title,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
