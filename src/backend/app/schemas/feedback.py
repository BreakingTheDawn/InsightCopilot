# ========================================
# Project Insight Copilot v0.2
# Feedback Pydantic 模型
# ========================================
# 定义用户反馈的 API 请求/响应数据模型
# ========================================

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class FeedbackCreate(BaseModel):
    """
    创建反馈的请求模型
    用于提交用户对 AI 回答的反馈

    字段说明：
    - helpful: 是否有帮助（必填）
    - accuracy_score: 准确性评分 1-5（可选）
    - citation_score: 引用评分 1-5（可选）
    - hallucination_flag: 疑似幻觉标记（可选：yes / no / unsure）
    - comment: 用户备注（可选）
    """

    helpful: bool = Field(
        ...,
        description="是否有帮助：true（有帮助）/ false（无帮助）"
    )

    accuracy_score: Optional[int] = Field(
        default=None,
        ge=1,
        le=5,
        description="准确性评分：1-5，1 表示非常不准确，5 表示非常准确"
    )

    citation_score: Optional[int] = Field(
        default=None,
        ge=1,
        le=5,
        description="引用评分：1-5，1 表示引用质量很差，5 表示引用质量很好"
    )

    hallucination_flag: Optional[str] = Field(
        default=None,
        description="疑似幻觉标记：yes（是）/ no（否）/ unsure（不确定）"
    )

    comment: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="用户备注，最多 1000 字符"
    )

    @field_validator("hallucination_flag")
    @classmethod
    def validate_hallucination_flag(cls, v: Optional[str]) -> Optional[str]:
        """
        验证 hallucination_flag 字段值
        只允许：yes / no / unsure / None
        """
        if v is None:
            return v
        allowed_values = ["yes", "no", "unsure"]
        if v not in allowed_values:
            raise ValueError(f"hallucination_flag 必须是以下值之一：{allowed_values}")
        return v

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "helpful": True,
                    "accuracy_score": 5,
                    "citation_score": 4,
                    "hallucination_flag": "no",
                    "comment": "回答很准确，引用的资料也很有帮助！"
                },
                {
                    "helpful": False,
                    "accuracy_score": 2,
                    "citation_score": 1,
                    "hallucination_flag": "yes",
                    "comment": "回答中提到的函数在代码中不存在"
                }
            ]
        }
    }


class FeedbackResponse(BaseModel):
    """
    反馈详情的响应模型
    用于 API 返回反馈信息
    """

    id: str = Field(description="反馈唯一标识符")
    message_id: str = Field(description="关联的 AI 回答消息 ID")
    helpful: bool = Field(description="是否有帮助")
    accuracy_score: Optional[int] = Field(default=None, description="准确性评分 1-5")
    citation_score: Optional[int] = Field(default=None, description="引用评分 1-5")
    hallucination_flag: Optional[str] = Field(default=None, description="疑似幻觉标记：yes / no / unsure")
    comment: Optional[str] = Field(default=None, description="用户备注")
    created_at: datetime = Field(description="创建时间")

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "examples": [
                {
                    "id": "550e8400-e29b-41d4-a716-446655440030",
                    "message_id": "550e8400-e29b-41d4-a716-446655440021",
                    "helpful": True,
                    "accuracy_score": 5,
                    "citation_score": 4,
                    "hallucination_flag": "no",
                    "comment": "回答很准确，引用的资料也很有帮助！",
                    "created_at": "2026-04-30T12:00:10"
                }
            ]
        }
    }
