# ========================================
# Project Insight Copilot v0.2
# Project 数据模型
# ========================================
# 定义项目管理的数据模型
# ========================================

import uuid
from datetime import datetime
from typing import Optional, Dict, Any

from sqlalchemy import String, Text, DateTime, func
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Project(Base):
    """
    项目数据模型
    用于管理用户创建的项目，每个项目可以包含多个文件和分析任务
    
    字段说明：
    - id: 项目唯一标识符（UUID）
    - name: 项目名称
    - type: 项目类型（如：web_app, mobile_app, backend_service等）
    - analysis_goals: 分析目标（JSON格式，存储用户选择的分析目标）
    - user_role: 用户角色（如：developer, tester, manager等）
    - description: 项目背景描述
    - status: 项目状态（active, archived, deleted等）
    - created_at: 创建时间
    - updated_at: 更新时间
    """
    
    __tablename__ = "projects"
    
    # 主键：使用 UUID 作为项目标识符
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        comment="项目唯一标识符"
    )
    
    # 项目名称
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="项目名称"
    )
    
    # 项目类型
    type: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="项目类型"
    )
    
    # 分析目标（JSON格式）
    # 示例：["code_understanding", "risk_analysis", "handover_check"]
    analysis_goals: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        comment="分析目标"
    )
    
    # 用户角色
    user_role: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="用户角色"
    )
    
    # 项目背景描述
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="项目背景描述"
    )
    
    # 项目状态
    # active: 活跃项目
    # archived: 已归档
    # deleted: 已删除（软删除）
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
        comment="项目状态"
    )
    
    # 创建时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        comment="创建时间"
    )
    
    # 更新时间
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
        comment="更新时间"
    )
    
    def __repr__(self) -> str:
        return f"<Project(id={self.id}, name={self.name})>"
    
    # 关系：关联到 FileAsset 模型
    # 用于通过项目查询关联的文件列表
    # lazy="select" 表示在访问时才加载
    # cascade="all, delete-orphan" 表示删除项目时同时删除关联的文件
    files: Mapped[list["FileAsset"]] = relationship(  # noqa: F821
        "FileAsset",
        back_populates="project",
        lazy="select",
        cascade="all, delete-orphan"
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """
        将模型转换为字典格式
        用于 API 响应
        """
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "analysis_goals": self.analysis_goals,
            "user_role": self.user_role,
            "description": self.description,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
