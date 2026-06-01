# ========================================
# Project Insight Copilot v0.2
# Strategy Router Service - 策略路由服务
# ========================================
# 根据问题类型路由到相应的处理策略
# 本阶段只实现分类和路由，不实现最终调用链分析
# ========================================

from enum import Enum
from typing import Dict, Any, Optional, List
from dataclasses import dataclass

from app.services.question_type_service import (
    QuestionType,
    QuestionTypeClassifier,
    classify_question
)


# ========================================
# 处理策略枚举
# ========================================
class ProcessingStrategy(Enum):
    """
    处理策略枚举
    
    根据 02_TDD_开发实现版.md 中的 Chat Service 问题类型策略：
    
    | 问题类型 | 推荐策略 |
    |---|---|
    | 项目背景 / 模块说明 | RAG |
    | 文档解释 / 需求解释 | RAG |
    | 风险提示 | RAG + Guardrail |
    | 调用链 / 代码路径 | 候选文件召回 + 长上下文 |
    | 资料缺失判断 | Health Check + RAG |
    """
    
    # RAG 策略：检索增强生成
    # 适用于：项目背景、模块说明、文档解释
    RAG = "rag"
    
    # RAG + Guardrail 策略：带护栏检查的 RAG
    # 适用于：风险提示类问题，需要额外的 Guardrail 检查
    RAG_WITH_GUARDRAIL = "rag_with_guardrail"
    
    # 候选文件召回 + 长上下文策略
    # 适用于：调用链 / 代码路径分析
    # 注意：MVP 不使用纯向量检索做调用链确定结论
    CANDIDATE_RETRIEVAL_LONG_CONTEXT = "candidate_retrieval_long_context"
    
    # Health Check + RAG 策略
    # 适用于：资料缺失判断
    HEALTH_CHECK_WITH_RAG = "health_check_with_rag"
    
    # 兜底策略：通用处理
    GENERAL_FALLBACK = "general_fallback"


# ========================================
# 路由结果数据类
# ========================================
@dataclass
class RoutingResult:
    """
    路由结果数据类
    
    包含问题分类结果和路由决策的完整信息
    """
    
    # 原始问题
    question: str
    
    # 识别出的问题类型
    question_type: QuestionType
    
    # 选择的处理策略
    strategy: ProcessingStrategy
    
    # 分类置信度
    confidence: float
    
    # 匹配到的关键词
    matched_keywords: List[str]
    
    # 分类理由
    classification_reasons: str
    
    # 策略选择理由
    strategy_reasons: str
    
    # 边界情况标记
    # - is_ambiguous: 是否存在歧义（匹配到多个类型）
    # - is_low_confidence: 是否低置信度
    # - needs_health_check: 是否需要先检查资料健康度
    # - needs_guardrail: 是否需要 Guardrail 检查
    boundary_flags: Dict[str, bool]
    
    # 附加元数据（如所有匹配的类型、历史上下文影响等）
    metadata: Dict[str, Any]


# ========================================
# 问题类型到策略的映射
# ========================================
TYPE_TO_STRATEGY_MAP = {
    # 项目背景 -> RAG
    QuestionType.PROJECT_BACKGROUND: ProcessingStrategy.RAG,
    
    # 模块说明 -> RAG
    QuestionType.MODULE_SUMMARY: ProcessingStrategy.RAG,
    
    # 文档解释 -> RAG
    QuestionType.DOCUMENT_EXPLANATION: ProcessingStrategy.RAG,
    
    # 风险提示 -> RAG + Guardrail
    QuestionType.RISK_HINT: ProcessingStrategy.RAG_WITH_GUARDRAIL,
    
    # 调用链 -> 候选文件召回 + 长上下文
    # 注意：MVP 不使用纯向量检索做调用链确定结论
    QuestionType.CALL_CHAIN: ProcessingStrategy.CANDIDATE_RETRIEVAL_LONG_CONTEXT,
    
    # 资料缺失判断 -> Health Check + RAG
    QuestionType.MATERIAL_MISSING: ProcessingStrategy.HEALTH_CHECK_WITH_RAG,
    
    # 通用未知 -> 兜底策略
    QuestionType.GENERAL_UNKNOWN: ProcessingStrategy.GENERAL_FALLBACK,
}


# ========================================
# 策略描述
# ========================================
STRATEGY_DESCRIPTIONS = {
    ProcessingStrategy.RAG: """
RAG（检索增强生成）策略：
- 适用场景：项目背景、模块说明、文档解释类问题
- 处理流程：
  1. 向量检索获取相关文档片段
  2. 组装 Prompt 包含检索结果
  3. 调用大模型生成回答
  4. 绑定引用来源
- 优势：基于已有的文档资料，回答有迹可循
""",
    
    ProcessingStrategy.RAG_WITH_GUARDRAIL: """
RAG + Guardrail 策略：
- 适用场景：风险提示类问题
- 处理流程：
  1. 向量检索获取相关风险信息
  2. 组装 Prompt 包含检索结果
  3. 调用大模型生成风险分析
  4. Guardrail 检查：
     - 验证风险是否有证据支持
     - 检查是否夸大风险等级
     - 确保没有证据的风险标记为待验证
  5. 绑定引用来源
- 约束：高风险必须有证据支持，不能输出"验收通过/不通过"结论
""",
    
    ProcessingStrategy.CANDIDATE_RETRIEVAL_LONG_CONTEXT: """
候选文件召回 + 长上下文策略：
- 适用场景：调用链 / 代码路径分析
- 重要约束（MVP 规范）：
  - 禁止使用纯向量检索做调用链确定结论
  - 禁止实现 GraphRAG（Phase 2 能力）
  - 必须把结果拆成 Confirmed / Inferred / Unknown Steps
- 处理流程：
  1. 根据关键词、文件名、路径、RAG 结果找候选文件
  2. 判断候选文件数量和上下文长度
  3. 将 2-3 个核心文件完整内容或大块内容输入长上下文模型
  4. 模型输出候选调用链
  5. 每一步绑定文件名和行号范围
  6. 没有证据的步骤标记为推断或未知
- 输出要求：
  - Confirmed Call Step：有文件与行号证据支持
  - Inferred Call Step：基于上下文推断，但缺少直接调用证据
  - Unknown Step：当前资料不足，无法确认
""",
    
    ProcessingStrategy.HEALTH_CHECK_WITH_RAG: """
Health Check + RAG 策略：
- 适用场景：资料缺失判断类问题
- 处理流程：
  1. 获取最新的资料健康度报告
  2. 检查文件类型覆盖度、解析成功率
  3. 向量检索是否有相关的资料说明
  4. 综合健康度报告和检索结果生成回答
  5. 提示缺失资料建议
- 输出内容：
  - 当前资料健康度评分
  - 文件覆盖情况
  - 缺失资料列表
  - 任务适配度判断
""",
    
    ProcessingStrategy.GENERAL_FALLBACK: """
通用兜底策略：
- 适用场景：无法明确归类的问题
- 处理流程：
  1. 尝试通用 RAG 检索
  2. 如果检索结果相关度低，降低回答置信度
  3. 显式说明这是基于现有资料的尝试性回答
- 约束：
  - 置信度必须标记为 low
  - 证据等级必须标记为 insufficient
  - 不能编造项目细节
""",
}


# ========================================
# 策略路由服务
# ========================================
class StrategyRouter:
    """
    策略路由服务
    
    职责：
    1. 接收用户问题
    2. 调用 QuestionTypeClassifier 识别问题类型
    3. 根据类型映射到处理策略
    4. 处理边界情况
    5. 返回路由结果
    
    边界情况处理：
    - 低置信度分类：降低回答置信度，显式告知用户
    - 多类型歧义：选择优先级高的策略，记录歧义点
    - 调用链类型：确保不使用纯向量检索硬做结论
    """
    
    def __init__(self):
        """初始化策略路由服务"""
        self.classifier = QuestionTypeClassifier()
        self.type_to_strategy = TYPE_TO_STRATEGY_MAP
    
    def route(
        self, 
        question: str, 
        conversation_history: Optional[List[Dict[str, Any]]] = None,
        project_context: Optional[Dict[str, Any]] = None
    ) -> RoutingResult:
        """
        路由用户问题到处理策略
        
        参数：
        - question: 用户问题文本
        - conversation_history: 对话历史（可选）
        - project_context: 项目上下文（可选），包含：
          - has_health_report: 是否有健康度报告
          - material_health_score: 资料健康度评分
          - indexed_file_count: 已索引文件数量
        
        返回：
        - RoutingResult: 路由结果
        """
        # 1. 识别问题类型
        question_type, classification_details = self.classifier.classify(
            question, conversation_history
        )
        
        matched_keywords = classification_details.get("matched_keywords", [])
        confidence = classification_details.get("confidence", 0.0)
        reasons = classification_details.get("reasons", "")
        all_matches = classification_details.get("all_matches", {})
        
        # 2. 确定处理策略
        strategy = self._determine_strategy(question_type)
        
        # 3. 检测边界情况
        boundary_flags = self._detect_boundary_conditions(
            question_type, 
            confidence, 
            all_matches,
            strategy,
            project_context
        )
        
        # 4. 生成策略选择理由
        strategy_reasons = self._generate_strategy_reasons(
            question_type, 
            strategy, 
            boundary_flags
        )
        
        # 5. 构建元数据
        metadata = {
            "all_matched_types": all_matches,
            "conversation_history_used": conversation_history is not None and len(conversation_history) > 0,
            "project_context_used": project_context is not None,
        }
        
        # 6. 构建并返回路由结果
        return RoutingResult(
            question=question,
            question_type=question_type,
            strategy=strategy,
            confidence=confidence,
            matched_keywords=matched_keywords,
            classification_reasons=reasons,
            strategy_reasons=strategy_reasons,
            boundary_flags=boundary_flags,
            metadata=metadata
        )
    
    def _determine_strategy(self, question_type: QuestionType) -> ProcessingStrategy:
        """
        根据问题类型确定处理策略
        
        参数：
        - question_type: 问题类型
        
        返回：
        - ProcessingStrategy: 处理策略
        """
        return self.type_to_strategy.get(
            question_type, 
            ProcessingStrategy.GENERAL_FALLBACK
        )
    
    def _detect_boundary_conditions(
        self,
        question_type: QuestionType,
        confidence: float,
        all_matches: Dict[str, Any],
        strategy: ProcessingStrategy,
        project_context: Optional[Dict[str, Any]]
    ) -> Dict[str, bool]:
        """
        检测边界情况
        
        参数：
        - question_type: 问题类型
        - confidence: 分类置信度
        - all_matches: 所有匹配的类型
        - strategy: 选择的策略
        - project_context: 项目上下文
        
        返回：
        - Dict[str, bool]: 边界标记
        """
        flags = {
            "is_ambiguous": False,           # 是否存在歧义
            "is_low_confidence": False,       # 是否低置信度
            "needs_health_check": False,      # 是否需要健康检查
            "needs_guardrail": False,         # 是否需要 Guardrail
            "needs_candidate_retrieval": False, # 是否需要候选文件召回
        }
        
        # 1. 歧义检测：匹配到多个类型
        if all_matches and len(all_matches) > 1:
            flags["is_ambiguous"] = True
        
        # 2. 低置信度检测
        if confidence < 0.4:
            flags["is_low_confidence"] = True
        
        # 3. 健康检查需求
        if strategy == ProcessingStrategy.HEALTH_CHECK_WITH_RAG:
            flags["needs_health_check"] = True
        
        # 4. Guardrail 需求
        if strategy == ProcessingStrategy.RAG_WITH_GUARDRAIL:
            flags["needs_guardrail"] = True
        
        # 5. 候选文件召回需求（调用链分析）
        if strategy == ProcessingStrategy.CANDIDATE_RETRIEVAL_LONG_CONTEXT:
            flags["needs_candidate_retrieval"] = True
        
        # 6. 低置信度时也可能需要健康检查确认
        if flags["is_low_confidence"] and project_context:
            health_score = project_context.get("material_health_score")
            if health_score and health_score < 50:
                flags["needs_health_check"] = True
        
        return flags
    
    def _generate_strategy_reasons(
        self,
        question_type: QuestionType,
        strategy: ProcessingStrategy,
        boundary_flags: Dict[str, bool]
    ) -> str:
        """
        生成策略选择理由
        
        参数：
        - question_type: 问题类型
        - strategy: 处理策略
        - boundary_flags: 边界标记
        
        返回：
        - str: 策略选择理由
        """
        type_names = {
            QuestionType.PROJECT_BACKGROUND: "项目背景",
            QuestionType.MODULE_SUMMARY: "模块说明",
            QuestionType.DOCUMENT_EXPLANATION: "文档解释",
            QuestionType.RISK_HINT: "风险提示",
            QuestionType.CALL_CHAIN: "调用链分析",
            QuestionType.MATERIAL_MISSING: "资料缺失判断",
            QuestionType.GENERAL_UNKNOWN: "通用未知",
        }
        
        strategy_names = {
            ProcessingStrategy.RAG: "RAG（检索增强生成）",
            ProcessingStrategy.RAG_WITH_GUARDRAIL: "RAG + Guardrail",
            ProcessingStrategy.CANDIDATE_RETRIEVAL_LONG_CONTEXT: "候选文件召回 + 长上下文",
            ProcessingStrategy.HEALTH_CHECK_WITH_RAG: "Health Check + RAG",
            ProcessingStrategy.GENERAL_FALLBACK: "通用兜底",
        }
        
        type_name = type_names.get(question_type, "未知类型")
        strategy_name = strategy_names.get(strategy, "未知策略")
        
        reasons = f"问题类型识别为「{type_name}」，路由到「{strategy_name}」策略。"
        
        # 添加边界情况说明
        boundary_notes = []
        if boundary_flags.get("is_ambiguous"):
            boundary_notes.append("问题存在歧义，匹配到多个类型")
        if boundary_flags.get("is_low_confidence"):
            boundary_notes.append("分类置信度较低")
        if boundary_flags.get("needs_guardrail"):
            boundary_notes.append("需要 Guardrail 检查确保风险分析合规")
        if boundary_flags.get("needs_candidate_retrieval"):
            boundary_notes.append("需要候选文件召回，禁止纯向量检索硬做结论")
        
        if boundary_notes:
            reasons += f" 注意：{'; '.join(boundary_notes)}。"
        
        return reasons


# ========================================
# 便捷函数
# ========================================
_default_router = None


def get_router() -> StrategyRouter:
    """获取默认的策略路由实例（单例）"""
    global _default_router
    if _default_router is None:
        _default_router = StrategyRouter()
    return _default_router


def route_question(
    question: str, 
    conversation_history: Optional[List[Dict[str, Any]]] = None,
    project_context: Optional[Dict[str, Any]] = None
) -> RoutingResult:
    """
    便捷函数：路由用户问题
    
    参数：
    - question: 用户问题文本
    - conversation_history: 对话历史（可选）
    - project_context: 项目上下文（可选）
    
    返回：
    - RoutingResult: 路由结果
    """
    router = get_router()
    return router.route(question, conversation_history, project_context)
