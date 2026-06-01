# ========================================
# Project Insight Copilot v0.2
# ChatSession Pydantic 模型
# ========================================
# 定义 AI 对话会话的 API 请求/响应数据模型
# ========================================

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


# ========================================
# 请求模型
# ========================================

class ChatSessionCreate(BaseModel):
    """
    创建会话的请求模型
    
    字段说明：
    - title: 会话标题（可选，默认为 "新对话"）
    """
    
    title: Optional[str] = Field(
        default=None,
        max_length=255,
        description="会话标题（可选，默认为 '新对话'）"
    )
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "title": "项目架构问题"
                }
            ]
        }
    }


# ========================================
# 响应模型
# ========================================

class ChatSessionResponse(BaseModel):
    """
    会话详情的响应模型
    用于 API 返回会话信息
    
    字段说明：
    - id: 会话唯一标识符
    - project_id: 所属项目 ID
    - title: 会话标题
    - created_at: 创建时间
    - updated_at: 更新时间
    """
    
    id: str = Field(description="会话唯一标识符")
    project_id: str = Field(description="所属项目 ID")
    title: Optional[str] = Field(default=None, description="会话标题")
    created_at: datetime = Field(description="创建时间")
    updated_at: datetime = Field(description="更新时间")
    
    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "examples": [
                {
                    "id": "550e8400-e29b-41d4-a716-446655440010",
                    "project_id": "550e8400-e29b-41d4-a716-446655440000",
                    "title": "项目架构问题",
                    "created_at": "2026-04-30T12:00:00",
                    "updated_at": "2026-04-30T12:05:00"
                }
            ]
        }
    }


class ChatSessionListResponse(BaseModel):
    """
    会话列表的响应模型
    用于返回项目下的所有会话列表
    """
    
    sessions: List[ChatSessionResponse] = Field(description="会话列表")
    total: int = Field(description="会话总数")
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "sessions": [
                        {
                            "id": "550e8400-e29b-41d4-a716-446655440010",
                            "project_id": "550e8400-e29b-41d4-a716-446655440000",
                            "title": "项目架构问题",
                            "created_at": "2026-04-30T12:00:00",
                            "updated_at": "2026-04-30T12:05:00"
                        }
                    ],
                    "total": 1
                }
            ]
        }
    }
