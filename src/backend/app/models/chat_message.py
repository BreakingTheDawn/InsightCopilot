# ========================================
# Project Insight Copilot v0.2
# ChatMessage 数据模型
# ========================================
# 定义 AI 对话消息的数据模型
# 每条消息属于一个会话，支持用户和 AI 角色
# ========================================

import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List

from sqlalchemy import String, Text, DateTime, func, ForeignKey, Integer
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ChatMessage(Base):
    """
    AI 对话消息数据模型
    用于存储用户和 AI 的对话消息
    
    字段说明：
    - id: 消息唯一标识符（UUID）
    - session_id: 所属会话 ID
    - project_id: 所属项目 ID（冗余字段，便于查询）
    - role: 消息角色（user / assistant）
    - content: 消息内容
    - question_type: 问题类型（仅用户消息，用于策略路由）
    - classification_confidence: 分类置信度（0-1）
    - matched_keywords: 匹配到的关键词（JSON 格式）
    - citations: 引用来源（JSON 格式，存储相关文档片段）
    - confidence_level: 可信度等级（high / medium / low）
    - evidence_level: 证据等级（strong / weak / insufficient）
    - strategy: 使用的策略（rag / rag_with_guardrail / candidate_retrieval / health_check / fallback）
    - token_usage: Token 消耗数量
    - latency_ms: 响应耗时（毫秒）
    - created_at: 创建时间
    """
    
    __tablename__ = "chat_messages"
    
    # 主键：使用 UUID 作为消息标识符
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        comment="消息唯一标识符"
    )
    
    # 外键：关联到会话
    session_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("chat_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="所属会话 ID"
    )
    
    # 项目 ID（冗余字段，便于直接按项目查询所有消息）
    project_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="所属项目 ID"
    )
    
    # 消息角色
    # user: 用户发送的消息
    # assistant: AI 生成的回答
    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="消息角色：user / assistant"
    )
    
    # 消息内容
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="消息内容"
    )
    
    # ========================================
    # 以下字段主要用于用户问题（user 角色）
    # 用于问题类型识别和策略路由
    # ========================================
    
    # 问题类型
    # 可选值：project_background / module_summary / document_explanation
    #         risk_hint / call_chain / material_missing / general_unknown
    question_type: Mapped[Optional[str]] = mapped_column(
        String(30),
        nullable=True,
        comment="问题类型：用于策略路由决策"
    )
    
    # 分类置信度（0-1）
    # 存储问题类型识别的置信度，用于边界情况处理
    classification_confidence: Mapped[Optional[float]] = mapped_column(
        nullable=True,
        comment="分类置信度（0-1）"
    )
    
    # 匹配到的关键词（JSON 格式）
    # 存储识别过程中匹配到的关键词列表，用于分析和调试
    matched_keywords: Mapped[Optional[List[str]]] = mapped_column(
        JSON,
        nullable=True,
        comment="匹配到的关键词列表"
    )
    
    # ========================================
    # 以下字段主要用于 AI 回答（assistant 角色）
    # ========================================
    
    # 引用来源（JSON 格式）
    # 示例：[{"file_name": "README.md", "start_line": 1, "end_line": 20, "content": "..."}, ...]
    citations: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        comment="引用来源（相关文档片段）"
    )
    
    # 可信度等级
    # high: 高可信度，有充分证据支持
    # medium: 中等可信度，部分证据支持
    # low: 低可信度，缺乏直接证据
    confidence_level: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        comment="可信度等级：high / medium / low"
    )
    
    # 证据等级
    # strong: 强证据，有直接文档或代码支持
    # weak: 弱证据，基于上下文推断
    # insufficient: 证据不足，无法确认
    evidence_level: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        comment="证据等级：strong / weak / insufficient"
    )
    
    # 使用的策略
    # rag: RAG 检索增强生成
    # long_context: 长上下文分析
    # health_check: 健康度检查结果
    strategy: Mapped[Optional[str]] = mapped_column(
        String(30),
        nullable=True,
        comment="使用的策略：rag / long_context / health_check"
    )
    
    # Token 消耗数量
    token_usage: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Token 消耗数量"
    )
    
    # 响应耗时（毫秒）
    latency_ms: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="响应耗时（毫秒）"
    )
    
    # ========================================
    # Guardrail 检查相关字段（AI 回答专用）
    # ========================================
    
    # Guardrail 检查结果（JSON 格式）
    # 包含：has_unsupported_claims, missing_citations, needs_revision 等
    guardrail_check_result: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        comment="Guardrail 检查结果"
    )
    
    # 降级/重写结果（JSON 格式）
    # 包含：action, warning_added, confidence_downgraded 等
    downgrade_result: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        comment="降级/重写结果"
    )
    
    # 原始回答（在降级/重写之前）
    # 用于审计和调试
    original_answer: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="原始回答（降级/重写前）"
    )
    
    # 是否需要重写
    # 来自 Guardrail 检查结果的 needs_revision 字段
    needs_revision: Mapped[Optional[bool]] = mapped_column(
        nullable=True,
        comment="是否需要重写"
    )
    
    # Guardrail 发现的问题列表（JSON 格式）
    # 例如：["存在无引用支持的强结论", "关键结论缺少引用"]
    guardrail_issues: Mapped[Optional[List[str]]] = mapped_column(
        JSON,
        nullable=True,
        comment="Guardrail 发现的问题列表"
    )
    
    # 创建时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        comment="创建时间"
    )
    
    def __repr__(self) -> str:
        return f"<ChatMessage(id={self.id}, session_id={self.session_id}, role={self.role})>"
    
    # 关系：关联到 ChatSession 模型
    session: Mapped["ChatSession"] = relationship(  # noqa: F821
        "ChatSession",
        back_populates="messages"
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """
        将模型转换为字典格式
        用于 API 响应
        """
        return {
            "id": self.id,
            "session_id": self.session_id,
            "project_id": self.project_id,
            "role": self.role,
            "content": self.content,
            # 问题类型识别相关字段（用户消息）
            "question_type": self.question_type,
            "classification_confidence": self.classification_confidence,
            "matched_keywords": self.matched_keywords,
            # AI 回答相关字段
            "citations": self.citations,
            "confidence_level": self.confidence_level,
            "evidence_level": self.evidence_level,
            "strategy": self.strategy,
            "token_usage": self.token_usage,
            "latency_ms": self.latency_ms,
            # Guardrail 检查相关字段
            "guardrail_check_result": self.guardrail_check_result,
            "downgrade_result": self.downgrade_result,
            "needs_revision": self.needs_revision,
            "guardrail_issues": self.guardrail_issues,
            # 原始回答（仅用于审计，通常不返回给前端）
            # "original_answer": self.original_answer,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
