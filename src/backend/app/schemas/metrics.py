# ========================================
# Project Insight Copilot v0.2
# Metrics Pydantic 模型
# ========================================
# 定义项目指标统计的 API 响应数据模型
# ========================================

from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field


class MetricItem(BaseModel):
    """
    单个指标项的数据模型
    包含指标值和说明信息
    """

    value: Optional[float] = Field(
        default=None,
        description="指标值，无数据时为 null"
    )

    description: str = Field(
        description="指标含义说明"
    )

    data_points: int = Field(
        default=0,
        description="用于计算该指标的数据点数量"
    )


class ProjectMetricsResponse(BaseModel):
    """
    项目指标统计的响应模型
    包含所有基础指标的计算结果
    """

    project_id: str = Field(
        description="项目 ID"
    )

    answer_accuracy: MetricItem = Field(
        description="回答准确率：准确性评分 ≥ 4 的回答数 / 总评分回答数"
    )

    citation_hit_rate: MetricItem = Field(
        description="引用命中率：引用评分 ≥ 4 的回答数 / 总评分回答数"
    )

    hallucination_rate: MetricItem = Field(
        description="幻觉标记率：被标记为疑似幻觉的回答数 / 总评分回答数"
    )

    user_adoption_rate: MetricItem = Field(
        description="用户采纳率：点击有帮助的回答数 / 总反馈回答数"
    )

    avg_response_latency: MetricItem = Field(
        description="平均响应时延：所有 AI 回答耗时总和 / 回答数量（单位：毫秒）"
    )

    avg_agent_latency: MetricItem = Field(
        description="平均 Agent 耗时：所有 AgentRun 耗时总和 / AgentRun 数量（单位：毫秒）"
    )

    avg_material_health: MetricItem = Field(
        description="平均资料健康度：项目资料健康度评分均值（0-100）"
    )

    summary: Dict[str, Any] = Field(
        default_factory=dict,
        description="统计概览信息，包含各维度的数据总量"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "project_id": "proj_123",
                    "answer_accuracy": {
                        "value": 0.85,
                        "description": "回答准确率：准确性评分 ≥ 4 的回答数 / 总评分回答数",
                        "data_points": 20
                    },
                    "citation_hit_rate": {
                        "value": 0.75,
                        "description": "引用命中率：引用评分 ≥ 4 的回答数 / 总评分回答数",
                        "data_points": 20
                    },
                    "hallucination_rate": {
                        "value": 0.05,
                        "description": "幻觉标记率：被标记为疑似幻觉的回答数 / 总评分回答数",
                        "data_points": 20
                    },
                    "user_adoption_rate": {
                        "value": 0.9,
                        "description": "用户采纳率：点击有帮助的回答数 / 总反馈回答数",
                        "data_points": 30
                    },
                    "avg_response_latency": {
                        "value": 2500.5,
                        "description": "平均响应时延：所有 AI 回答耗时总和 / 回答数量（单位：毫秒）",
                        "data_points": 50
                    },
                    "avg_agent_latency": {
                        "value": 15000.0,
                        "description": "平均 Agent 耗时：所有 AgentRun 耗时总和 / AgentRun 数量（单位：毫秒）",
                        "data_points": 10
                    },
                    "avg_material_health": {
                        "value": 72.5,
                        "description": "平均资料健康度：项目资料健康度评分均值（0-100）",
                        "data_points": 5
                    },
                    "summary": {
                        "total_feedback": 30,
                        "total_answers": 50,
                        "total_agent_runs": 10,
                        "total_health_reports": 5
                    }
                }
            ]
        }
    }


# ========================================
# 低质量回答相关模型
# ========================================

class LowQualityAnswerItem(BaseModel):
    """
    低质量回答列表项
    准确性评分 < 4 的回答
    """

    message_id: str = Field(description="消息 ID")
    session_id: str = Field(description="会话 ID")
    question: str = Field(description="用户问题")
    answer_summary: str = Field(description="回答内容摘要")
    accuracy_score: int = Field(description="准确性评分")
    created_at: datetime = Field(description="创建时间")


class LowQualityAnswerListResponse(BaseModel):
    """
    低质量回答列表响应
    """

    items: List[LowQualityAnswerItem] = Field(description="低质量回答列表")
    total: int = Field(description="总数")


class HallucinationAnswerItem(BaseModel):
    """
    疑似幻觉回答列表项
    被标记为 hallucination_flag = "yes" 的回答
    """

    message_id: str = Field(description="消息 ID")
    session_id: str = Field(description="会话 ID")
    question: str = Field(description="用户问题")
    answer_summary: str = Field(description="回答内容摘要")
    comment: Optional[str] = Field(default=None, description="用户备注")
    created_at: datetime = Field(description="创建时间")


class HallucinationAnswerListResponse(BaseModel):
    """
    疑似幻觉回答列表响应
    """

    items: List[HallucinationAnswerItem] = Field(description="疑似幻觉回答列表")
    total: int = Field(description="总数")


class LowCitationAnswerItem(BaseModel):
    """
    低引用评分回答列表项
    引用评分 < 4 的回答
    """

    message_id: str = Field(description="消息 ID")
    session_id: str = Field(description="会话 ID")
    question: str = Field(description="用户问题")
    answer_summary: str = Field(description="回答内容摘要")
    citation_score: int = Field(description="引用评分")
    created_at: datetime = Field(description="创建时间")


class LowCitationAnswerListResponse(BaseModel):
    """
    低引用评分回答列表响应
    """

    items: List[LowCitationAnswerItem] = Field(description="低引用评分回答列表")
    total: int = Field(description="总数")
