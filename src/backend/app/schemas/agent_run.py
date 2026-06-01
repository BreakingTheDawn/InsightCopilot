# ========================================
# Project Insight Copilot v0.2
# AgentRun Pydantic 模型
# ========================================
# 定义 Agent 异步任务的 API 请求/响应数据模型
# ========================================

from datetime import datetime
from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, Field

from app.models.agent_run import AgentRunStatus, AgentType


# ========================================
# 枚举类型定义
# ========================================
AgentTypeLiteral = Literal[
    "project_overview",
    "question_roadmap",
    "risk_handover_check",
    "call_chain_analysis",
    "material_health_check",
]

AgentRunStatusLiteral = Literal[
    "pending",
    "running",
    "retrieving",
    "generating",
    "checking",
    "completed",
    "failed",
]


# ========================================
# 请求模型
# ========================================
class AgentRunCreateRequest(BaseModel):
    """
    创建 AgentRun 的请求模型
    
    用于 POST /api/projects/{project_id}/agents/{agent_type}
    """
    
    input: Optional[Dict[str, Any]] = Field(
        default=None,
        description="任务输入参数（JSON 格式）"
    )
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "input": {
                        "question": "请分析项目的整体架构",
                        "options": {
                            "include_risk": True,
                            "detail_level": "high"
                        }
                    }
                }
            ]
        }
    }


# ========================================
# 响应模型
# ========================================
class AgentRunCreateResponse(BaseModel):
    """
    创建 AgentRun 的响应模型
    
    用于 POST 接口的立即返回
    """
    
    run_id: str = Field(
        description="任务唯一标识符",
        alias="id"
    )
    
    status: AgentRunStatusLiteral = Field(
        default="running",
        description="任务初始状态"
    )
    
    progress_message: Optional[str] = Field(
        default="Agent task has started.",
        description="当前进度说明"
    )
    
    model_config = {
        "from_attributes": True,
        "populate_by_name": True,
        "json_schema_extra": {
            "examples": [
                {
                    "run_id": "550e8400-e29b-41d4-a716-446655440000",
                    "status": "running",
                    "progress_message": "Agent task has started."
                }
            ]
        }
    }


class AgentRunResponse(BaseModel):
    """
    AgentRun 的完整响应模型
    
    用于 GET /api/agent-runs/{run_id} 的轮询查询
    """
    
    run_id: str = Field(
        description="任务唯一标识符",
        alias="id"
    )
    
    project_id: str = Field(
        description="所属项目 ID"
    )
    
    agent_type: AgentTypeLiteral = Field(
        description="Agent 类型"
    )
    
    status: AgentRunStatusLiteral = Field(
        description="任务状态"
    )
    
    progress_message: Optional[str] = Field(
        default=None,
        description="当前进度说明"
    )
    
    input: Optional[Dict[str, Any]] = Field(
        default=None,
        description="任务输入参数"
    )
    
    output: Optional[Dict[str, Any]] = Field(
        default=None,
        description="任务输出结果（completed 时填充）"
    )
    
    citations: Optional[List[Dict[str, Any]]] = Field(
        default=None,
        description="引用来源列表"
    )
    
    error_message: Optional[str] = Field(
        default=None,
        description="错误信息（failed 时填充）"
    )
    
    token_usage: Optional[int] = Field(
        default=None,
        description="Token 消耗数量"
    )
    
    latency_ms: Optional[int] = Field(
        default=None,
        description="总耗时（毫秒）"
    )
    
    created_at: datetime = Field(
        description="创建时间"
    )
    
    completed_at: Optional[datetime] = Field(
        default=None,
        description="完成时间"
    )
    
    model_config = {
        "from_attributes": True,
        "populate_by_name": True,
        "json_schema_extra": {
            "examples": [
                {
                    "run_id": "550e8400-e29b-41d4-a716-446655440000",
                    "project_id": "550e8400-e29b-41d4-a716-446655440001",
                    "agent_type": "project_overview",
                    "status": "running",
                    "progress_message": "正在检索相关资料...",
                    "input": {"question": "请分析项目架构"},
                    "output": None,
                    "citations": None,
                    "error_message": None,
                    "token_usage": None,
                    "latency_ms": None,
                    "created_at": "2026-05-01T12:00:00Z",
                    "completed_at": None
                },
                {
                    "run_id": "550e8400-e29b-41d4-a716-446655440000",
                    "project_id": "550e8400-e29b-41d4-a716-446655440001",
                    "agent_type": "project_overview",
                    "status": "completed",
                    "progress_message": "任务已完成。",
                    "input": {"question": "请分析项目架构"},
                    "output": {
                        "overview": {
                            "modules": [
                                {"name": "api", "description": "API 层"},
                                {"name": "service", "description": "服务层"}
                            ],
                            "architecture": "分层架构"
                        }
                    },
                    "citations": [
                        {"file_path": "src/main.py", "start_line": 1, "end_line": 50}
                    ],
                    "error_message": None,
                    "token_usage": 1500,
                    "latency_ms": 5200,
                    "created_at": "2026-05-01T12:00:00Z",
                    "completed_at": "2026-05-01T12:00:05Z"
                },
                {
                    "run_id": "550e8400-e29b-41d4-a716-446655440000",
                    "project_id": "550e8400-e29b-41d4-a716-446655440001",
                    "agent_type": "project_overview",
                    "status": "failed",
                    "progress_message": "任务执行失败。",
                    "input": {"question": "请分析项目架构"},
                    "output": None,
                    "citations": None,
                    "error_message": "连接大模型服务超时，请稍后重试",
                    "token_usage": 0,
                    "latency_ms": 30000,
                    "created_at": "2026-05-01T12:00:00Z",
                    "completed_at": "2026-05-01T12:00:30Z"
                }
            ]
        }
    }
