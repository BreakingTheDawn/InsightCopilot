# ========================================
# Project Insight Copilot v0.2
# ChatMessage Pydantic 模型
# ========================================
# 定义 AI 对话消息的 API 请求/响应数据模型
# ========================================

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# ========================================
# 请求模型
# ========================================

class ChatMessageCreate(BaseModel):
    """
    创建消息的请求模型
    用于发送用户消息
    
    字段说明：
    - content: 消息内容（用户问题）
    """
    
    content: str = Field(
        ...,
        min_length=1,
        description="消息内容（用户问题）"
    )
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "content": "这个项目的主要模块有哪些？"
                }
            ]
        }
    }


# ========================================
# 引用来源模型
# ========================================

class CitationItem(BaseModel):
    """
    引用来源项
    用于存储 AI 回答中引用的文档片段信息
    """
    
    file_name: Optional[str] = Field(default=None, description="引用的文件名")
    file_path: Optional[str] = Field(default=None, description="引用的文件路径")
    start_line: Optional[int] = Field(default=None, description="起始行号")
    end_line: Optional[int] = Field(default=None, description="结束行号")
    content: Optional[str] = Field(default=None, description="引用的内容片段")
    similarity_score: Optional[float] = Field(default=None, description="相似度分数")
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "file_name": "README.md",
                    "file_path": "/docs/README.md",
                    "start_line": 10,
                    "end_line": 30,
                    "content": "项目主要模块包括：用户管理、订单管理、商品管理...",
                    "similarity_score": 0.85
                }
            ]
        }
    }


# ========================================
# 响应模型
# ========================================

class ChatMessageResponse(BaseModel):
    """
    消息详情的响应模型
    用于 API 返回消息信息
    
    字段说明：
    - id: 消息唯一标识符
    - session_id: 所属会话 ID
    - project_id: 所属项目 ID
    - role: 消息角色（user / assistant）
    - content: 消息内容
    - question_type: 问题类型（仅用户消息）
    - classification_confidence: 分类置信度（0-1）
    - matched_keywords: 匹配到的关键词列表
    - citations: 引用来源列表
    - confidence_level: 可信度等级（high / medium / low）
    - evidence_level: 证据等级（strong / weak / insufficient）
    - strategy: 使用的策略
    - token_usage: Token 消耗数量
    - latency_ms: 响应耗时（毫秒）
    - created_at: 创建时间
    """
    
    id: str = Field(description="消息唯一标识符")
    session_id: str = Field(description="所属会话 ID")
    project_id: str = Field(description="所属项目 ID")
    role: str = Field(description="消息角色：user / assistant")
    content: str = Field(description="消息内容")
    
    # 问题类型识别相关字段（用户消息）
    question_type: Optional[str] = Field(
        default=None, 
        description="问题类型：project_background / module_summary / document_explanation / risk_hint / call_chain / material_missing / general_unknown"
    )
    classification_confidence: Optional[float] = Field(
        default=None, 
        description="分类置信度（0-1）"
    )
    matched_keywords: Optional[List[str]] = Field(
        default=None, 
        description="匹配到的关键词列表"
    )
    
    # AI 回答相关字段
    citations: Optional[List[CitationItem]] = Field(
        default=None, 
        description="引用来源列表（AI 回答专用）"
    )
    confidence_level: Optional[str] = Field(
        default=None, 
        description="可信度等级：high / medium / low"
    )
    evidence_level: Optional[str] = Field(
        default=None, 
        description="证据等级：strong / weak / insufficient"
    )
    strategy: Optional[str] = Field(
        default=None, 
        description="使用的策略：rag / rag_with_guardrail / candidate_retrieval / health_check / fallback"
    )
    token_usage: Optional[int] = Field(
        default=None, 
        description="Token 消耗数量"
    )
    latency_ms: Optional[int] = Field(
        default=None, 
        description="响应耗时（毫秒）"
    )
    
    # Guardrail 检查相关字段
    guardrail_check_result: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Guardrail 检查结果（包含 has_unsupported_claims, missing_citations, needs_revision 等）"
    )
    downgrade_result: Optional[Dict[str, Any]] = Field(
        default=None,
        description="降级/重写结果（包含 action, warning_added 等）"
    )
    needs_revision: Optional[bool] = Field(
        default=None,
        description="是否需要重写（来自 Guardrail 检查）"
    )
    guardrail_issues: Optional[List[str]] = Field(
        default=None,
        description="Guardrail 发现的问题列表"
    )
    
    created_at: datetime = Field(description="创建时间")
    
    has_feedback: bool = Field(
        default=False,
        description="是否已提交用户反馈"
    )
    
    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "examples": [
                {
                    "id": "550e8400-e29b-41d4-a716-446655440020",
                    "session_id": "550e8400-e29b-41d4-a716-446655440010",
                    "project_id": "550e8400-e29b-41d4-a716-446655440000",
                    "role": "user",
                    "content": "这个项目的主要模块有哪些？",
                    "citations": None,
                    "confidence_level": None,
                    "evidence_level": None,
                    "strategy": None,
                    "token_usage": None,
                    "latency_ms": None,
                    "created_at": "2026-04-30T12:00:00"
                },
                {
                    "id": "550e8400-e29b-41d4-a716-446655440021",
                    "session_id": "550e8400-e29b-41d4-a716-446655440010",
                    "project_id": "550e8400-e29b-41d4-a716-446655440000",
                    "role": "assistant",
                    "content": "根据项目文档，这个项目主要包含以下模块：\n1. 用户管理模块\n2. 订单管理模块\n3. 商品管理模块",
                    "citations": [
                        {
                            "file_name": "README.md",
                            "file_path": "/docs/README.md",
                            "start_line": 10,
                            "end_line": 30,
                            "content": "项目主要模块包括：用户管理、订单管理、商品管理...",
                            "similarity_score": 0.85
                        }
                    ],
                    "confidence_level": "high",
                    "evidence_level": "strong",
                    "strategy": "rag",
                    "token_usage": 1500,
                    "latency_ms": 2500,
                    "created_at": "2026-04-30T12:00:05"
                }
            ]
        }
    }


# ========================================
# 边界情况标记模型
# ========================================
class BoundaryFlags(BaseModel):
    """
    边界情况标记
    用于指示路由决策中的特殊情况
    """
    
    is_ambiguous: bool = Field(
        default=False, 
        description="是否存在歧义（匹配到多个类型）"
    )
    is_low_confidence: bool = Field(
        default=False, 
        description="是否低置信度分类"
    )
    needs_health_check: bool = Field(
        default=False, 
        description="是否需要先检查资料健康度"
    )
    needs_guardrail: bool = Field(
        default=False, 
        description="是否需要 Guardrail 检查"
    )
    needs_candidate_retrieval: bool = Field(
        default=False, 
        description="是否需要候选文件召回（调用链分析专用）"
    )
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "is_ambiguous": False,
                    "is_low_confidence": False,
                    "needs_health_check": False,
                    "needs_guardrail": True,
                    "needs_candidate_retrieval": False
                }
            ]
        }
    }


# ========================================
# 路由决策响应模型
# ========================================
class RoutingDecision(BaseModel):
    """
    路由决策响应
    包含问题分类结果和策略路由决策
    """
    
    question_type: str = Field(
        description="识别出的问题类型"
    )
    strategy: str = Field(
        description="选择的处理策略"
    )
    confidence: float = Field(
        description="分类置信度（0-1）"
    )
    matched_keywords: List[str] = Field(
        default_factory=list,
        description="匹配到的关键词列表"
    )
    classification_reasons: str = Field(
        description="分类理由说明"
    )
    strategy_reasons: str = Field(
        description="策略选择理由说明"
    )
    boundary_flags: BoundaryFlags = Field(
        description="边界情况标记"
    )
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "question_type": "call_chain",
                    "strategy": "candidate_retrieval_long_context",
                    "confidence": 0.85,
                    "matched_keywords": ["调用链", "执行流程"],
                    "classification_reasons": "识别为调用链分析类问题（置信度：高）。匹配到关键词：调用链、执行流程",
                    "strategy_reasons": "问题类型识别为「调用链分析」，路由到「候选文件召回 + 长上下文」策略。注意：需要候选文件召回，禁止纯向量检索硬做结论。",
                    "boundary_flags": {
                        "is_ambiguous": False,
                        "is_low_confidence": False,
                        "needs_health_check": False,
                        "needs_guardrail": False,
                        "needs_candidate_retrieval": True
                    }
                }
            ]
        }
    }


# ========================================
# 发送消息响应模型
# ========================================
class SendMessageResponse(BaseModel):
    """
    发送消息的响应模型
    包含用户消息、路由决策和 AI 回答

    回答结构必须包含：
    1. 结论摘要
    2. 已确认信息
    3. 合理推断
    4. 资料不足或不确定点
    5. 建议追问
    """

    user_message: ChatMessageResponse = Field(
        description="用户消息（包含问题类型识别结果）"
    )
    routing_decision: RoutingDecision = Field(
        description="路由决策结果"
    )
    assistant_message: Optional[ChatMessageResponse] = Field(
        default=None,
        description="AI 回答消息（包含结构化回答和引用来源）"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "user_message": {
                        "id": "550e8400-e29b-41d4-a716-446655440020",
                        "session_id": "550e8400-e29b-41d4-a716-446655440010",
                        "project_id": "550e8400-e29b-41d4-a716-446655440000",
                        "role": "user",
                        "content": "这个项目的主要模块有哪些？",
                        "question_type": "project_background",
                        "classification_confidence": 0.85,
                        "matched_keywords": ["项目", "模块"],
                        "citations": None,
                        "confidence_level": None,
                        "evidence_level": None,
                        "strategy": "rag",
                        "token_usage": None,
                        "latency_ms": None,
                        "created_at": "2026-04-30T12:00:00"
                    },
                    "routing_decision": {
                        "question_type": "project_background",
                        "strategy": "rag",
                        "confidence": 0.85,
                        "matched_keywords": ["项目", "模块"],
                        "classification_reasons": "识别为项目背景类问题（置信度：高）。",
                        "strategy_reasons": "路由到 RAG 策略。",
                        "boundary_flags": {
                            "is_ambiguous": False,
                            "is_low_confidence": False,
                            "needs_health_check": False,
                            "needs_guardrail": False,
                            "needs_candidate_retrieval": False
                        }
                    },
                    "assistant_message": {
                        "id": "550e8400-e29b-41d4-a716-446655440021",
                        "session_id": "550e8400-e29b-41d4-a716-446655440010",
                        "project_id": "550e8400-e29b-41d4-a716-446655440000",
                        "role": "assistant",
                        "content": "## 结论摘要\n根据项目资料，这是一个关于...的问题。\n\n## 已确认信息\n- ...\n\n## 合理推断\n- ...\n\n## 资料不足或不确定点\n- ...\n\n## 建议追问\n1. ...",
                        "citations": [
                            {
                                "file_name": "README.md",
                                "file_path": "/docs/README.md",
                                "start_line": 10,
                                "end_line": 30,
                                "content": "项目主要模块包括...",
                                "similarity_score": 0.85
                            }
                        ],
                        "confidence_level": "high",
                        "evidence_level": "strong",
                        "strategy": "rag",
                        "token_usage": 1500,
                        "latency_ms": 2500,
                        "created_at": "2026-04-30T12:00:05"
                    }
                }
            ]
        }
    }


class ChatMessageListResponse(BaseModel):
    """
    消息列表的响应模型
    用于返回会话下的所有消息列表
    """
    
    messages: List[ChatMessageResponse] = Field(description="消息列表")
    total: int = Field(description="消息总数")
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "messages": [
                        {
                            "id": "550e8400-e29b-41d4-a716-446655440020",
                            "session_id": "550e8400-e29b-41d4-a716-446655440010",
                            "project_id": "550e8400-e29b-41d4-a716-446655440000",
                            "role": "user",
                            "content": "这个项目的主要模块有哪些？",
                            "question_type": None,
                            "classification_confidence": None,
                            "matched_keywords": None,
                            "citations": None,
                            "confidence_level": None,
                            "evidence_level": None,
                            "strategy": None,
                            "token_usage": None,
                            "latency_ms": None,
                            "created_at": "2026-04-30T12:00:00"
                        },
                        {
                            "id": "550e8400-e29b-41d4-a716-446655440021",
                            "session_id": "550e8400-e29b-41d4-a716-446655440010",
                            "project_id": "550e8400-e29b-41d4-a716-446655440000",
                            "role": "assistant",
                            "content": "根据项目文档，这个项目主要包含以下模块...",
                            "question_type": None,
                            "classification_confidence": None,
                            "matched_keywords": None,
                            "citations": [],
                            "confidence_level": "high",
                            "evidence_level": "strong",
                            "strategy": "rag",
                            "token_usage": 1500,
                            "latency_ms": 2500,
                            "created_at": "2026-04-30T12:00:05"
                        }
                    ],
                    "total": 2
                }
            ]
        }
    }
