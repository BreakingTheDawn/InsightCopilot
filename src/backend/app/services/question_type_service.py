# ========================================
# Project Insight Copilot v0.2
# Question Type Service - 问题类型识别服务
# ========================================
# 根据用户问题自动识别问题类型，为策略路由提供基础
# ========================================

from enum import Enum
from typing import List, Dict, Any, Optional, Tuple
import re


# ========================================
# 问题类型枚举
# ========================================
class QuestionType(Enum):
    """
    问题类型枚举
    
    根据 02_TDD_开发实现版.md 中的 Chat Service 问题类型策略定义：
    
    | 问题类型 | 推荐策略 |
    |---|---|
    | 项目背景 / 模块说明 | RAG |
    | 文档解释 / 需求解释 | RAG |
    | 风险提示 | RAG + Guardrail |
    | 调用链 / 代码路径 | 候选文件召回 + 长上下文 |
    | 资料缺失判断 | Health Check + RAG |
    """
    
    # 项目背景类问题：询问项目整体信息、目标、用户等
    PROJECT_BACKGROUND = "project_background"
    
    # 模块说明类问题：询问某个模块的功能、职责、作用
    MODULE_SUMMARY = "module_summary"
    
    # 文档解释类问题：询问某段文档或需求的具体含义
    DOCUMENT_EXPLANATION = "document_explanation"
    
    # 风险提示类问题：询问潜在风险、交接风险、技术债务等
    RISK_HINT = "risk_hint"
    
    # 调用链类问题：询问代码执行路径、函数调用关系、数据流等
    CALL_CHAIN = "call_chain"
    
    # 资料缺失判断类问题：询问当前资料是否完整、缺少什么
    MATERIAL_MISSING = "material_missing"
    
    # 通用未知类型：无法明确归类的问题
    GENERAL_UNKNOWN = "general_unknown"


# ========================================
# 问题类型关键词映射
# ========================================
TYPE_KEYWORDS = {
    # 项目背景类问题关键词
    QuestionType.PROJECT_BACKGROUND: [
        # 直接询问项目信息
        "这个项目", "该项目", "项目是什么", "项目介绍", "项目简介",
        "项目目标", "项目目的", "项目做什么", "项目功能", "项目定位",
        "什么项目", "这是什么项目", "这是一个什么项目",
        # 询问整体架构
        "整体架构", "系统架构", "技术架构", "架构概览", "系统概览",
        # 询问用户/受众
        "目标用户", "使用人群", "用户群体", "面向谁", "给谁用",
        # 询问背景
        "项目背景", "业务背景", "技术背景", "来龙去脉",
        # 英文关键词
        "what is this project", "project overview", "system overview",
        "purpose of this project", "project goals", "project background",
    ],
    
    # 模块说明类问题关键词
    QuestionType.MODULE_SUMMARY: [
        # 询问模块功能
        "模块是什么", "模块功能", "模块作用", "模块职责", "模块负责",
        "什么模块", "哪个模块", "模块介绍", "模块说明", "模块概览",
        # 询问组件/服务
        "这个组件", "该组件", "组件功能", "组件作用", "组件职责",
        "这个服务", "该服务", "服务功能", "服务作用", "服务职责",
        # 询问某部分做什么
        "做什么的", "负责什么", "作用是什么", "功能是什么",
        "xxx是做什么", "xxx负责什么", "xxx有什么用",
        # 英文关键词
        "what does this module", "module function", "module responsibility",
        "service purpose", "component overview",
    ],
    
    # 文档解释类问题关键词
    QuestionType.DOCUMENT_EXPLANATION: [
        # 直接询问解释
        "什么意思", "是什么意思", "解释一下", "请解释", "帮我理解",
        "如何理解", "什么含义", "含义是什么", "请说明",
        # 询问文档内容
        "这段文档", "这部分内容", "文档里说", "需求里说",
        "这句话是什么", "这一段讲什么", "这个章节",
        # 询问术语/概念
        "这个术语", "这个概念", "什么是", "什么叫", "定义是什么",
        # 英文关键词
        "what does this mean", "explain this", "help me understand",
        "what is xxx", "definition of", "documentation says",
    ],
    
    # 风险提示类问题关键词
    QuestionType.RISK_HINT: [
        # 直接询问风险
        "有什么风险", "潜在风险", "风险点", "技术风险", "业务风险",
        "交接风险", "移交风险", "隐患", "问题点", "需要注意",
        # 询问技术债务
        "技术债务", "代码债务", "遗留问题", "历史包袱", "债务",
        # 询问交接相关
        "交接需要注意", "移交注意", "风险提示", "风险预警",
        # 询问依赖风险
        "依赖风险", "外部依赖", "单点故障", "瓶颈",
        # 英文关键词
        "what are the risks", "potential issues", "technical debt",
        "handover risks", "things to watch", "warning signs",
    ],
    
    # 调用链类问题关键词
    QuestionType.CALL_CHAIN: [
        # 直接询问调用链
        "调用链", "调用关系", "执行流程", "执行路径", "代码路径",
        "调用顺序", "函数调用", "方法调用", "怎么调用", "如何调用",
        # 询问数据流
        "数据流", "数据流向", "数据怎么传", "参数传递", "请求流程",
        # 询问入口/出口
        "入口在哪里", "从哪里开始", "起点是什么", "终点是什么",
        "主流程", "核心流程", "请求处理流程",
        "入口方法", "入口函数", "入口点",
        # 询问函数/方法关系
        "谁调用了", "被谁调用", "调用了谁", "依赖关系",
        "类方法调用关系", "方法调用关系", "函数调用关系",
        # 询问具体功能实现
        "这个功能怎么实现", "xxx是怎么实现的", "实现流程",
        # 英文关键词
        "call chain", "execution flow", "data flow", "who calls",
        "method calls", "function calls", "request flow",
        "how is this implemented", "implementation path",
        "code path", "entry point", "entry method",
        "call graph", "method invocation",
    ],
    
    # 资料缺失判断类问题关键词
    QuestionType.MATERIAL_MISSING: [
        # 直接询问资料完整性
        "资料完整", "资料够不够", "材料够吗", "文档完整",
        "缺少什么", "缺什么", "需要补充", "还需要什么",
        # 询问健康度
        "健康度", "资料健康", "材料健康", "文档健康",
        # 询问是否足够
        "是否足够", "能不能分析", "是否支持", "资料情况",
        # 询问缺失部分
        "缺失部分", "缺少的文档", "缺少的材料", "不完整",
        # 英文关键词
        "missing materials", "insufficient documentation", "what's missing",
        "material health", "health check", "do we have enough",
    ],
}


# ========================================
# 问题类型识别服务
# ========================================
class QuestionTypeClassifier:
    """
    问题类型分类器
    
    基于关键词匹配和规则引擎，将用户问题分类到预定义的问题类型。
    
    分类策略：
    1. 精确匹配：检查问题中是否包含各类型的关键词
    2. 优先级排序：当匹配到多个类型时，根据业务优先级选择
    3. 默认兜底：无法匹配时返回 GENERAL_UNKNOWN
    
    业务优先级（高到低）：
    - call_chain（需要特殊处理，不能用纯向量检索）
    - risk_hint（需要 Guardrail）
    - material_missing（需要 Health Check）
    - project_background / module_summary / document_explanation（RAG 即可）
    """
    
    def __init__(self):
        """初始化分类器"""
        self.type_keywords = TYPE_KEYWORDS
        self.priority_order = [
            QuestionType.CALL_CHAIN,       # 优先级 1：需要候选文件召回 + 长上下文
            QuestionType.RISK_HINT,         # 优先级 2：需要 RAG + Guardrail
            QuestionType.MATERIAL_MISSING,  # 优先级 3：需要 Health Check + RAG
            QuestionType.PROJECT_BACKGROUND, # 优先级 4：RAG
            QuestionType.MODULE_SUMMARY,    # 优先级 4：RAG
            QuestionType.DOCUMENT_EXPLANATION,  # 优先级 4：RAG
        ]
    
    def classify(self, question: str, conversation_history: Optional[List[Dict[str, Any]]] = None) -> Tuple[QuestionType, Dict[str, Any]]:
        """
        分类用户问题
        
        参数：
        - question: 用户问题文本
        - conversation_history: 对话历史（可选），用于上下文理解
        
        返回：
        - Tuple[QuestionType, Dict]: 问题类型和分类详情
          - 分类详情包含：
            - matched_keywords: 匹配到的关键词列表
            - confidence: 置信度（0-1）
            - reasons: 分类理由说明
        """
        if not question or not question.strip():
            return QuestionType.GENERAL_UNKNOWN, {
                "matched_keywords": [],
                "confidence": 0.0,
                "reasons": "问题为空或空白"
            }
        
        # 预处理问题文本
        processed_question = self._preprocess_question(question)
        
        # 收集所有匹配的类型和关键词
        type_matches = {}
        
        for qtype, keywords in self.type_keywords.items():
            matched = self._match_keywords(processed_question, keywords)
            if matched:
                type_matches[qtype] = matched

        # 具名 Service 职责问法比通用“请说明”更具体，应优先走服务说明语义。
        if self._is_named_service_responsibility(processed_question):
            type_matches.setdefault(QuestionType.MODULE_SUMMARY, []).append("named service responsibility")
        
        # 根据优先级选择类型
        selected_type, matched_keywords = self._select_by_priority(type_matches)
        
        # 计算置信度
        confidence = self._calculate_confidence(selected_type, matched_keywords, processed_question)
        
        # 生成分类理由
        reasons = self._generate_reasons(selected_type, matched_keywords, confidence)
        
        return selected_type, {
            "matched_keywords": matched_keywords,
            "confidence": confidence,
            "reasons": reasons,
            "all_matches": {k.value: v for k, v in type_matches.items()} if type_matches else {}
        }
    
    def _preprocess_question(self, question: str) -> str:
        """
        预处理问题文本
        
        处理步骤：
        1. 转小写
        2. 去除多余空白
        3. 保留基本标点（用于后续可能的语义分析）
        """
        # 转小写（英文关键词匹配）
        processed = question.lower()
        # 去除多余空白
        processed = re.sub(r'\s+', ' ', processed).strip()
        return processed

    def _is_named_service_responsibility(self, question: str) -> bool:
        """识别包含具名 Service 和职责词的服务说明问题。"""
        return bool(
            re.search(r"\b[a-z][a-z0-9_]*service\b", question)
            and re.search(r"职责|负责|作用|功能|responsibilit(?:y|ies)|purpose", question)
        )
    
    def _match_keywords(self, question: str, keywords: List[str]) -> List[str]:
        """
        检查问题是否包含任一关键词
        
        参数：
        - question: 预处理后的问题文本
        - keywords: 关键词列表
        
        返回：
        - List[str]: 匹配到的关键词列表
        """
        matched = []
        for keyword in keywords:
            # 使用单词边界匹配，避免部分匹配
            # 对于中文关键词，直接包含匹配
            keyword_lower = keyword.lower()
            
            if keyword_lower in question:
                # 检查是否是独立的匹配（避免部分匹配，如"风险"匹配到"风险提示"）
                # 对于中文，简单的包含匹配即可，因为关键词已经是语义单元
                matched.append(keyword)
        
        return matched
    
    def _select_by_priority(self, type_matches: Dict[QuestionType, List[str]]) -> Tuple[QuestionType, List[str]]:
        """
        根据业务优先级选择问题类型
        
        当匹配到多个类型时，选择优先级最高的类型。
        
        参数：
        - type_matches: 类型到匹配关键词的映射
        
        返回：
        - Tuple[QuestionType, List[str]]: 选中的类型和匹配关键词
        """
        if not type_matches:
            return QuestionType.GENERAL_UNKNOWN, []
        
        # 按优先级顺序检查
        for qtype in self.priority_order:
            if qtype in type_matches:
                return qtype, type_matches[qtype]
        
        # 兜底：返回最后一个匹配的类型
        remaining_types = list(type_matches.keys())
        if remaining_types:
            return remaining_types[0], type_matches[remaining_types[0]]
        
        return QuestionType.GENERAL_UNKNOWN, []
    
    def _calculate_confidence(self, qtype: QuestionType, keywords: List[str], question: str) -> float:
        """
        计算分类置信度
        
        置信度计算规则：
        1. 关键词数量越多，置信度越高
        2. 关键词在问题中出现的位置越重要（开头/结尾），置信度越高
        3. 问题长度适中时置信度较高
        
        参数：
        - qtype: 问题类型
        - keywords: 匹配到的关键词
        - question: 预处理后的问题文本
        
        返回：
        - float: 置信度（0-1）
        """
        if qtype == QuestionType.GENERAL_UNKNOWN:
            return 0.0
        
        if not keywords:
            return 0.1
        
        # 基础分：基于匹配关键词数量
        keyword_count = len(keywords)
        base_score = min(0.9, 0.3 + keyword_count * 0.2)
        
        # 位置加分：关键词出现在问题开头
        question_lower = question.lower()
        position_bonus = 0.0
        for keyword in keywords:
            keyword_lower = keyword.lower()
            # 检查关键词是否出现在问题前 30% 位置
            idx = question_lower.find(keyword_lower)
            if idx != -1 and idx < len(question_lower) * 0.3:
                position_bonus += 0.05
        
        # 问题长度因素
        question_length = len(question)
        length_factor = 1.0
        if question_length < 10:
            length_factor = 0.8  # 太短的问题置信度降低
        elif question_length > 200:
            length_factor = 0.9  # 太长的问题置信度略微降低
        
        confidence = min(1.0, base_score + position_bonus) * length_factor
        
        return round(confidence, 2)
    
    def _generate_reasons(self, qtype: QuestionType, keywords: List[str], confidence: float) -> str:
        """
        生成分类理由说明
        
        参数：
        - qtype: 问题类型
        - keywords: 匹配到的关键词
        - confidence: 置信度
        
        返回：
        - str: 分类理由说明
        """
        if qtype == QuestionType.GENERAL_UNKNOWN:
            return "问题无法匹配到任何预定义类型，将作为通用问题处理。"
        
        type_descriptions = {
            QuestionType.PROJECT_BACKGROUND: "项目背景类问题",
            QuestionType.MODULE_SUMMARY: "模块说明类问题",
            QuestionType.DOCUMENT_EXPLANATION: "文档解释类问题",
            QuestionType.RISK_HINT: "风险提示类问题",
            QuestionType.CALL_CHAIN: "调用链分析类问题",
            QuestionType.MATERIAL_MISSING: "资料缺失判断类问题",
        }
        
        description = type_descriptions.get(qtype, "未知类型")
        keywords_str = "、".join(keywords[:3])  # 最多显示 3 个关键词
        
        if len(keywords) > 3:
            keywords_str += f" 等 {len(keywords)} 个关键词"
        
        confidence_level = "高" if confidence >= 0.7 else "中" if confidence >= 0.4 else "低"
        
        return f"识别为{description}（置信度：{confidence_level}）。匹配到关键词：{keywords_str}"


# ========================================
# 便捷函数
# ========================================
_default_classifier = None


def get_classifier() -> QuestionTypeClassifier:
    """获取默认的问题类型分类器实例（单例）"""
    global _default_classifier
    if _default_classifier is None:
        _default_classifier = QuestionTypeClassifier()
    return _default_classifier


def classify_question(question: str, conversation_history: Optional[List[Dict[str, Any]]] = None) -> Tuple[QuestionType, Dict[str, Any]]:
    """
    便捷函数：分类用户问题
    
    参数：
    - question: 用户问题文本
    - conversation_history: 对话历史（可选）
    
    返回：
    - Tuple[QuestionType, Dict]: 问题类型和分类详情
    """
    classifier = get_classifier()
    return classifier.classify(question, conversation_history)
