# ========================================
# Project Insight Copilot v0.2
# AgentRun 数据模型
# ========================================
# 存储异步 Agent 任务的执行记录
# ========================================

import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List

from sqlalchemy import String, Text, DateTime, Integer, func, ForeignKey
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


# ========================================
# 状态枚举定义
# ========================================
class AgentRunStatus:
    """
    AgentRun 任务状态枚举
    
    状态流转：
    pending → running → retrieving → generating → checking → completed
                                                    ↘ failed
    """
    # 初始状态
    PENDING = "pending"
    
    # 执行中状态
    RUNNING = "running"
    RETRIEVING = "retrieving"
    GENERATING = "generating"
    CHECKING = "checking"
    
    # 终态
    COMPLETED = "completed"
    FAILED = "failed"
    
    # 所有状态列表
    ALL_STATUSES = [PENDING, RUNNING, RETRIEVING, GENERATING, CHECKING, COMPLETED, FAILED]
    
    # 活跃状态（非终态）
    ACTIVE_STATUSES = [PENDING, RUNNING, RETRIEVING, GENERATING, CHECKING]
    
    # 终态
    TERMINAL_STATUSES = [COMPLETED, FAILED]


# ========================================
# Agent 类型枚举定义
# ========================================
class AgentType:
    """
    Agent 类型枚举
    
    与现有代码中的命名保持一致：
    - health_check_service.py: project_overview, risk_handover_check, call_chain_analysis
    - frontend/types: PROJECT_OVERVIEW, RISK_HANDOVER_CHECK, CALL_CHAIN_ANALYSIS
    """
    # 项目全景地图
    PROJECT_OVERVIEW = "project_overview"
    
    # 追问路线
    QUESTION_ROADMAP = "question_roadmap"
    
    # 风险与交接检查
    RISK_HANDOVER_CHECK = "risk_handover_check"
    
    # 调用链分析
    CALL_CHAIN_ANALYSIS = "call_chain_analysis"
    
    # 资料健康度检查
    MATERIAL_HEALTH_CHECK = "material_health_check"
    
    # 所有类型列表
    ALL_TYPES = [
        PROJECT_OVERVIEW,
        QUESTION_ROADMAP,
        RISK_HANDOVER_CHECK,
        CALL_CHAIN_ANALYSIS,
        MATERIAL_HEALTH_CHECK,
    ]


class AgentRun(Base):
    """
    AgentRun 数据模型
    
    用于存储异步 Agent 任务的执行记录，支持：
    - 任务状态跟踪
    - 进度信息展示
    - 执行结果存储
    - 错误信息记录
    - 时延统计
    
    字段说明：
    - id: 任务唯一标识符（UUID）
    - project_id: 所属项目 ID（外键）
    - agent_type: Agent 类型（project_overview, question_roadmap, risk_handover_check, call_chain_analysis, material_health_check）
    - status: 任务状态（pending / running / retrieving / generating / checking / completed / failed）
    - progress_message: 当前进度说明文本
    - input: 任务输入参数（JSON）
    - output: 任务输出结果（JSON）
    - citations: 引用来源列表（JSON）
    - error_message: 错误信息文本（当 status = failed 时）
    - token_usage: Token 消耗数量
    - latency_ms: 总耗时（毫秒）
    - created_at: 任务创建时间
    - completed_at: 任务完成时间（成功或失败）
    """
    
    __tablename__ = "agent_runs"
    
    # 主键：使用 UUID 作为任务标识符
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        comment="任务唯一标识符"
    )
    
    # 所属项目 ID
    project_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="所属项目 ID"
    )
    
    # Agent 类型
    # 可选值：project_overview, question_roadmap, risk_handover_check, call_chain_analysis, material_health_check
    agent_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Agent 类型"
    )
    
    # 任务状态
    # 可选值：pending, running, retrieving, generating, checking, completed, failed
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=AgentRunStatus.PENDING,
        index=True,
        comment="任务状态"
    )
    
    # 当前进度说明
    # 例如："正在检索相关资料..."、"正在生成全景地图..."
    progress_message: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="当前进度说明"
    )
    
    # 任务输入参数
    # 示例：{"question": "请分析项目结构", "options": {"include_risk": true}}
    input: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        comment="任务输入参数"
    )
    
    # 任务输出结果
    # 示例：{"overview": {"modules": [...], "architecture": "..."}}
    output: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        comment="任务输出结果"
    )
    
    # 引用来源列表
    # 示例：[{"file_path": "src/main.py", "start_line": 1, "end_line": 50, "relevance": 0.95}]
    citations: Mapped[Optional[List[Dict[str, Any]]]] = mapped_column(
        JSON,
        nullable=True,
        comment="引用来源列表"
    )
    
    # 错误信息
    # 当 status = failed 时，记录具体的错误原因
    error_message: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="错误信息"
    )
    
    # Token 消耗
    # 记录执行过程中消耗的 Token 总数
    token_usage: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Token 消耗数量"
    )
    
    # 总耗时（毫秒）
    # 从 created_at 到 completed_at 的时间差
    latency_ms: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="总耗时（毫秒）"
    )
    
    # 创建时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        comment="创建时间"
    )
    
    # 完成时间
    # 无论是成功还是失败，都记录这个时间
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True,
        comment="完成时间"
    )
    
    # 关系：关联到 Project 模型
    project: Mapped["Project"] = relationship(  # noqa: F821
        "Project",
        lazy="select"
    )
    
    def __repr__(self) -> str:
        return f"<AgentRun(id={self.id}, agent_type={self.agent_type}, status={self.status})>"
    
    def to_dict(self) -> Dict[str, Any]:
        """
        将模型转换为字典格式
        用于 API 响应
        """
        return {
            "run_id": self.id,
            "project_id": self.project_id,
            "agent_type": self.agent_type,
            "status": self.status,
            "progress_message": self.progress_message,
            "input": self.input,
            "output": self.output,
            "citations": self.citations,
            "error_message": self.error_message,
            "token_usage": self.token_usage,
            "latency_ms": self.latency_ms,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }
    
    def is_terminal(self) -> bool:
        """
        判断任务是否已结束（处于终态）
        """
        return self.status in AgentRunStatus.TERMINAL_STATUSES
    
    def is_active(self) -> bool:
        """
        判断任务是否活跃（处于非终态）
        """
        return self.status in AgentRunStatus.ACTIVE_STATUSES
