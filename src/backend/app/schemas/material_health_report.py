# ========================================
# Project Insight Copilot v0.2
# MaterialHealthReport Pydantic 模型
# ========================================
# 定义健康度报告的 API 请求/响应数据模型
# ========================================

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# ========================================
# 嵌套模型
# ========================================

class FileCoverageItem(BaseModel):
    """
    单个文件类型的覆盖情况
    """
    
    exists: bool = Field(description="该类型文件是否存在")
    count: int = Field(description="该类型文件的数量")
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {"exists": True, "count": 2}
            ]
        }
    }


class FileCoverage(BaseModel):
    """
    文件类型覆盖情况
    """
    
    readme: FileCoverageItem = Field(description="README 文件覆盖情况")
    prd: FileCoverageItem = Field(description="PRD/需求文档覆盖情况")
    api_doc: FileCoverageItem = Field(description="接口文档覆盖情况")
    database_doc: FileCoverageItem = Field(description="数据库说明覆盖情况")
    code_file: FileCoverageItem = Field(description="代码文件覆盖情况")
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "readme": {"exists": True, "count": 1},
                    "prd": {"exists": True, "count": 2},
                    "api_doc": {"exists": False, "count": 0},
                    "database_doc": {"exists": False, "count": 0},
                    "code_file": {"exists": True, "count": 5}
                }
            ]
        }
    }


# ========================================
# 响应模型
# ========================================

class HealthReportResponse(BaseModel):
    """
    健康度报告的响应模型
    用于 POST /api/projects/{project_id}/health-check 
    和 GET /api/projects/{project_id}/health-report/latest 的响应
    """
    
    report_id: str = Field(description="报告唯一标识符", alias="id")
    project_id: str = Field(description="所属项目 ID")
    health_score: int = Field(ge=0, le=100, description="健康度评分（0-100）")
    parse_success_rate: float = Field(ge=0.0, le=1.0, description="解析成功率（0.0-1.0）")
    file_coverage: Dict[str, Any] = Field(description="文件类型覆盖情况")
    missing_materials: List[str] = Field(default_factory=list, description="缺失的关键文件类型列表")
    supported_tasks: List[str] = Field(default_factory=list, description="当前资料支持的分析任务列表")
    risky_tasks: List[str] = Field(default_factory=list, description="当前资料不适合的分析任务列表")
    recommendation: Optional[str] = Field(default=None, description="系统建议文本")
    created_at: datetime = Field(description="创建时间")
    
    model_config = {
        "from_attributes": True,
        "populate_by_name": True,
        "json_schema_extra": {
            "examples": [
                {
                    "report_id": "550e8400-e29b-41d4-a716-446655440000",
                    "project_id": "550e8400-e29b-41d4-a716-446655440001",
                    "health_score": 62,
                    "parse_success_rate": 0.86,
                    "file_coverage": {
                        "readme": {"exists": True, "count": 1},
                        "prd": {"exists": True, "count": 2},
                        "api_doc": {"exists": False, "count": 0},
                        "database_doc": {"exists": False, "count": 0},
                        "code_file": {"exists": True, "count": 5}
                    },
                    "missing_materials": ["api_doc", "database_doc"],
                    "supported_tasks": ["project_overview", "basic_module_summary"],
                    "risky_tasks": ["call_chain_analysis", "database_analysis", "risk_analysis"],
                    "recommendation": "当前资料支持项目背景理解和基础模块梳理，但缺少接口文档和数据库说明，不建议进行调用链分析和数据库结构分析。建议补充：数据库字典、核心接口文档。",
                    "created_at": "2026-04-30T12:00:00Z"
                }
            ]
        }
    }
    
    def get_score_level(self) -> str:
        """
        获取评分等级
        """
        if self.health_score >= 80:
            return "excellent"
        elif self.health_score >= 60:
            return "good"
        elif self.health_score >= 40:
            return "poor"
        else:
            return "critical"


class HealthCheckRequest(BaseModel):
    """
    健康度检查请求模型
    目前为空，预留未来扩展字段
    """
    
    model_config = {
        "json_schema_extra": {
            "examples": [{}]
        }
    }
