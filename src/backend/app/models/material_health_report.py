# ========================================
# Project Insight Copilot v0.2
# MaterialHealthReport 数据模型
# ========================================
# 存储资料健康度检查报告
# ========================================

import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List

from sqlalchemy import String, Text, DateTime, Integer, Float, func, ForeignKey
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class MaterialHealthReport(Base):
    """
    资料健康度报告数据模型
    
    用于存储每次健康度检查的结果，包含：
    - 健康度评分（0-100）
    - 解析成功率
    - 文件覆盖度
    - 缺失资料提示
    - 任务适配度判断
    - 系统建议
    
    字段说明：
    - id: 报告唯一标识符（UUID）
    - project_id: 所属项目 ID（外键）
    - health_score: 0-100 健康度评分
    - parse_success_rate: 解析成功率（0.0-1.0）
    - file_coverage: 文件类型覆盖情况（JSON）
    - missing_materials: 缺失的关键文件类型列表（JSON）
    - supported_tasks: 当前资料支持的分析任务列表（JSON）
    - risky_tasks: 当前资料不适合的分析任务列表（JSON）
    - recommendation: 系统建议文本
    - created_at: 创建时间
    """
    
    __tablename__ = "material_health_reports"
    
    # 主键：使用 UUID 作为报告标识符
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        comment="报告唯一标识符"
    )
    
    # 所属项目 ID
    project_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属项目 ID"
    )
    
    # 健康度评分（0-100）
    # 计算方式：(解析成功率 × 50% + 文件覆盖度 × 50%) × 100
    health_score: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="健康度评分（0-100）"
    )
    
    # 解析成功率（0.0-1.0）
    # 计算方式：已解析成功的文件数 / 总文件数
    parse_success_rate: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
        comment="解析成功率（0.0-1.0）"
    )
    
    # 文件类型覆盖情况（JSON）
    # 结构示例：
    # {
    #   "readme": {"exists": true, "count": 1},
    #   "prd": {"exists": true, "count": 2},
    #   "api_doc": {"exists": false, "count": 0},
    #   "database_doc": {"exists": false, "count": 0},
    #   "code_file": {"exists": true, "count": 5}
    # }
    file_coverage: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        comment="文件类型覆盖情况"
    )
    
    # 缺失的关键文件类型列表（JSON）
    # 示例：["api_doc", "database_doc"]
    missing_materials: Mapped[Optional[List[str]]] = mapped_column(
        JSON,
        nullable=True,
        comment="缺失的关键文件类型列表"
    )
    
    # 当前资料支持的分析任务列表（JSON）
    # 示例：["project_overview", "basic_module_summary"]
    supported_tasks: Mapped[Optional[List[str]]] = mapped_column(
        JSON,
        nullable=True,
        comment="当前资料支持的分析任务列表"
    )
    
    # 当前资料不适合的分析任务列表（JSON）
    # 示例：["call_chain_analysis", "database_analysis"]
    risky_tasks: Mapped[Optional[List[str]]] = mapped_column(
        JSON,
        nullable=True,
        comment="当前资料不适合的分析任务列表"
    )
    
    # 系统建议文本
    recommendation: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="系统建议文本"
    )
    
    # 创建时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        comment="创建时间"
    )
    
    # 关系：关联到 Project 模型
    # 用于通过报告查询所属项目
    project: Mapped["Project"] = relationship(  # noqa: F821
        "Project",
        lazy="select"
    )
    
    def __repr__(self) -> str:
        return f"<MaterialHealthReport(id={self.id}, project_id={self.project_id}, score={self.health_score})>"
    
    def to_dict(self) -> Dict[str, Any]:
        """
        将模型转换为字典格式
        用于 API 响应
        """
        return {
            "report_id": self.id,
            "project_id": self.project_id,
            "health_score": self.health_score,
            "parse_success_rate": self.parse_success_rate,
            "file_coverage": self.file_coverage,
            "missing_materials": self.missing_materials,
            "supported_tasks": self.supported_tasks,
            "risky_tasks": self.risky_tasks,
            "recommendation": self.recommendation,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
    
    def get_score_level(self) -> str:
        """
        获取评分等级
        根据 PRD 中的评分建议：
        - 80-100: 资料较完整
        - 60-79: 资料基本可用
        - 40-59: 资料不足
        - 0-39: 资料严重不足
        """
        if self.health_score >= 80:
            return "excellent"
        elif self.health_score >= 60:
            return "good"
        elif self.health_score >= 40:
            return "poor"
        else:
            return "critical"
    
    def get_score_level_display(self) -> str:
        """
        获取评分等级的显示文本
        """
        level_map = {
            "excellent": "资料较完整",
            "good": "资料基本可用",
            "poor": "资料不足",
            "critical": "资料严重不足"
        }
        return level_map.get(self.get_score_level(), "未知")
