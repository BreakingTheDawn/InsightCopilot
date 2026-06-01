# ========================================
# Project Insight Copilot v0.2
# Project Pydantic 模型
# ========================================
# 定义项目管理的 API 请求/响应数据模型
# ========================================

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# ========================================
# 请求模型
# ========================================

class ProjectCreate(BaseModel):
    """
    创建项目的请求模型
    
    字段说明：
    - name: 项目名称（必填）
    - type: 项目类型（可选）
    - analysis_goals: 分析目标（可选，JSON格式）
    - user_role: 用户角色（可选）
    - description: 项目描述（可选）
    """
    
    name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="项目名称"
    )
    
    type: Optional[str] = Field(
        default=None,
        max_length=50,
        description="项目类型，如：web_app, mobile_app, backend_service"
    )
    
    analysis_goals: Optional[List[str]] = Field(
        default=None,
        description="分析目标列表，如：['code_understanding', 'risk_analysis']"
    )
    
    user_role: Optional[str] = Field(
        default=None,
        max_length=50,
        description="用户角色，如：developer, tester, manager"
    )
    
    description: Optional[str] = Field(
        default=None,
        description="项目背景描述"
    )
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "name": "电商后台系统",
                    "type": "backend_service",
                    "analysis_goals": ["code_understanding", "risk_analysis", "handover_check"],
                    "user_role": "developer",
                    "description": "这是一个电商平台的后台管理系统，包含用户管理、订单管理、商品管理等模块。"
                }
            ]
        }
    }


class ProjectUpdate(BaseModel):
    """
    更新项目的请求模型
    
    所有字段都是可选的，只更新提供的字段
    """
    
    name: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=255,
        description="项目名称"
    )
    
    type: Optional[str] = Field(
        default=None,
        max_length=50,
        description="项目类型"
    )
    
    analysis_goals: Optional[List[str]] = Field(
        default=None,
        description="分析目标列表"
    )
    
    user_role: Optional[str] = Field(
        default=None,
        max_length=50,
        description="用户角色"
    )
    
    description: Optional[str] = Field(
        default=None,
        description="项目背景描述"
    )
    
    status: Optional[str] = Field(
        default=None,
        description="项目状态：active, archived"
    )


# ========================================
# 响应模型
# ========================================

class ProjectResponse(BaseModel):
    """
    项目详情的响应模型
    """
    
    id: str = Field(description="项目唯一标识符")
    name: str = Field(description="项目名称")
    type: Optional[str] = Field(default=None, description="项目类型")
    analysis_goals: Optional[List[str]] = Field(default=None, description="分析目标")
    user_role: Optional[str] = Field(default=None, description="用户角色")
    description: Optional[str] = Field(default=None, description="项目描述")
    status: str = Field(description="项目状态")
    created_at: datetime = Field(description="创建时间")
    updated_at: datetime = Field(description="更新时间")
    
    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "examples": [
                {
                    "id": "550e8400-e29b-41d4-a716-446655440000",
                    "name": "电商后台系统",
                    "type": "backend_service",
                    "analysis_goals": ["code_understanding", "risk_analysis", "handover_check"],
                    "user_role": "developer",
                    "description": "这是一个电商平台的后台管理系统...",
                    "status": "active",
                    "created_at": "2026-04-30T12:00:00",
                    "updated_at": "2026-04-30T12:00:00"
                }
            ]
        }
    }


class ProjectListResponse(BaseModel):
    """
    项目列表的响应模型
    """
    
    projects: List[ProjectResponse] = Field(description="项目列表")
    total: int = Field(description="项目总数")
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "projects": [
                        {
                            "id": "550e8400-e29b-41d4-a716-446655440000",
                            "name": "电商后台系统",
                            "type": "backend_service",
                            "status": "active",
                            "created_at": "2026-04-30T12:00:00",
                            "updated_at": "2026-04-30T12:00:00"
                        }
                    ],
                    "total": 1
                }
            ]
        }
    }
