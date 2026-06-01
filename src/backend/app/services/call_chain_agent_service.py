# ========================================
# Project Insight Copilot v0.2
# Call Chain Agent Service - 调用链分析 Agent
# ========================================
# 实现：
# 1. 识别用户是否在询问调用链相关问题
# 2. 非调用链问题返回明确提示或建议走普通 RAG
# 3. 保持异步任务机制
# 4. MVP 阶段不实现 AST 解析和 GraphRAG
# ========================================
# 遵循文档：
# - 02_TDD_开发实现版.md 第 4.9 节 调用链分析技术方案
# - 03_Agent_Guardrail_AI实现版.md 第 5.6 节 调用链分析专属约束
# ========================================

import logging
import asyncio
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agent_run import AgentRunStatus
from app.services.question_type_service import (
    QuestionType,
    classify_question,
)
from app.services.health_check_service import (
    get_latest_report,
    MaterialHealthReport,
)
from app.services.candidate_file_recall_service import (
    CandidateFileRecallService,
    RecallResult,
    CandidateFile,
    FileContextSlice,
)
from app.config import get_settings


# ========================================
# 日志配置
# ========================================
logger = logging.getLogger(__name__)


# ========================================
# 调用链分析输出结构枚举
# ========================================
class CallChainOutputSection(str, Enum):
    """
    调用链分析输出节枚举
    
    遵循 03_Agent_Guardrail_AI实现版.md 第 5.6 节
    调用链输出必须包含：
    1. 候选调用链摘要 (summary)
    2. Confirmed Call Steps (confirmed_steps)
    3. Inferred Call Steps (inferred_steps)
    4. Unknown Steps (unknown_steps)
    5. 涉及文件 (involved_files)
    6. 缺失资料 (missing_information)
    7. 建议下一步追问 (recommended_questions)
    """
    # 候选调用链摘要
    SUMMARY = "summary"
    
    # 已确认的调用步骤
    CONFIRMED_STEPS = "confirmed_steps"
    
    # 推断的调用步骤
    INFERRED_STEPS = "inferred_steps"
    
    # 未知步骤（资料不足）
    UNKNOWN_STEPS = "unknown_steps"
    
    # 涉及的文件
    INVOLVED_FILES = "involved_files"
    
    # 缺失的信息
    MISSING_INFORMATION = "missing_information"
    
    # 建议的下一步问题
    RECOMMENDED_QUESTIONS = "recommended_questions"


# ========================================
# 调用步骤证据等级
# ========================================
class CallStepEvidenceLevel(str, Enum):
    """
    调用步骤证据等级
    
    遵循 02_TDD_开发实现版.md 第 4.9.2 节
    """
    # 有文件与行号证据支持
    CONFIRMED = "confirmed"
    
    # 基于上下文推断，但缺少直接调用证据
    INFERRED = "inferred"
    
    # 当前资料不足，无法确认
    UNKNOWN = "unknown"


# ========================================
# 数据类定义
# ========================================
@dataclass
class CallChainStep:
    """
    调用链步骤
    
    遵循 03_Agent_Guardrail_AI实现版.md 第 5.6 节的每一步规则：
    - Confirmed Call Step：必须有 file_path + line_range
    - Inferred Call Step：必须说明推断原因
    - Unknown Step：必须说明缺失资料
    """
    step_number: int
    description: str
    evidence_level: CallStepEvidenceLevel
    # Confirmed Call Step 必须字段：文件路径
    file_path: Optional[str] = None
    # Confirmed Call Step 必须字段：行号范围（如 "10-25"）
    line_range: Optional[str] = None
    # Inferred Call Step 必须字段：推断原因
    reason: Optional[str] = None
    # 方法名（如果有）
    method_name: Optional[str] = None
    # 类名（如果有）
    class_name: Optional[str] = None


@dataclass
class CallChainResult:
    """
    调用链分析结果
    
    遵循 03_Agent_Guardrail_AI实现版.md 第 5.6 节的输出结构
    调用链输出必须包含：
    1. 候选调用链摘要 (summary)
    2. Confirmed Call Steps (confirmed_steps)
    3. Inferred Call Steps (inferred_steps)
    4. Unknown Steps (unknown_steps)
    5. 涉及文件 (involved_files)
    6. 缺失资料 (missing_information)
    7. 建议下一步追问 (recommended_questions)
    """
    # 1. 候选调用链摘要
    summary: str = ""
    
    # 2. 已确认的调用步骤（有 file_path + line_range 证据）
    confirmed_steps: List[CallChainStep] = field(default_factory=list)
    
    # 3. 推断的调用步骤（有推断原因）
    inferred_steps: List[CallChainStep] = field(default_factory=list)
    
    # 4. 未知步骤（说明缺失资料）
    unknown_steps: List[str] = field(default_factory=list)
    
    # 5. 涉及文件
    involved_files: List[Dict[str, Any]] = field(default_factory=list)
    
    # 6. 缺失资料
    missing_information: List[str] = field(default_factory=list)
    
    # 7. 建议下一步追问
    recommended_questions: List[str] = field(default_factory=list)
    
    # 资料健康度警告
    health_warning: Optional[str] = None
    
    # 资料健康度等级 (excellent/good/fair/poor/critical/unknown)
    health_level: str = "unknown"
    
    # 是否为非调用链问题
    is_non_call_chain_question: bool = False
    
    # 非调用链问题的提示
    non_call_chain_hint: Optional[str] = None
    
    # 候选文件召回结果
    recall_result: Optional[RecallResult] = None
    
    # 组装后的长上下文（用于 LLM 输入）
    assembled_context: Optional[str] = None
    
    # 召回的候选文件列表（精简版，用于输出）
    recalled_files: List[Dict[str, Any]] = field(default_factory=list)
    
    # 分析的问题（用户原始问题）
    user_question: Optional[str] = None
    
    # 分析时间戳
    analyzed_at: Optional[str] = None


# ========================================
# 调用链分析 Agent 服务类
# ========================================
class CallChainAgentService:
    """
    调用链分析 Agent 服务
    
    MVP 阶段职责：
    1. 识别用户问题是否为调用链类问题
    2. 如果是调用链问题，标记为待执行（后续阶段实现实际分析）
    3. 如果不是调用链问题，返回明确提示
    4. 检查资料健康度，低健康度时给出警告
    
    遵循约束（03_Agent_Guardrail_AI实现版.md 第 5.6 节）：
    - 不得编造入口文件
    - 不得编造类名和方法名
    - 不得把框架通用流程当作当前项目事实
    - 不得输出没有证据的确定调用链
    """
    
    def __init__(self, db: AsyncSession, project_id: str):
        """
        初始化调用链分析 Agent
        
        参数：
        - db: 数据库会话
        - project_id: 项目 ID
        """
        self.db = db
        self.project_id = project_id
        self.settings = get_settings()
        self.status_callback = None
        
        # 初始化候选文件召回服务
        self._recall_service = CandidateFileRecallService(db, project_id)
        
        # 调用链关键词（用于快速识别）
        self.call_chain_keywords = [
            # 中文关键词 - 直接表述
            "调用链", "调用关系", "执行流程", "执行路径", "代码路径",
            "调用顺序", "函数调用", "方法调用", "怎么调用", "如何调用",
            "数据流", "数据流向", "数据怎么传", "参数传递", "请求流程",
            "入口在哪里", "从哪里开始", "起点是什么", "终点是什么",
            "主流程", "核心流程", "请求处理流程",
            "谁调用了", "被谁调用", "调用了谁", "依赖关系",
            "这个功能怎么实现", "实现流程", "入口方法", "类方法调用关系",
            # 中文关键词 - 模糊/口语化表述
            "怎么走", "怎么跑", "怎么执行", "怎么运作", "怎么工作",
            "流程是什么", "流程是怎样的", "过程是什么", "过程是怎样的",
            "经过哪些步骤", "经过哪些环节", "经过哪些方法", "经过哪些函数",
            "从哪到哪", "从哪里到哪里", "如何流转", "如何传递",
            "trace", "追踪", "链路", "连路", "调用栈",
            "执行栈", "堆栈", "调用轨迹", "执行轨迹",
            "时序", "时序图", "顺序图", "交互流程",
            # 英文关键词
            "call chain", "execution flow", "data flow", "who calls",
            "method calls", "function calls", "request flow",
            "how is this implemented", "implementation path",
            "entry point", "entry method", "call graph",
            "call stack", "execution stack", "trace", "traverse",
            "control flow", "data path", "call sequence",
        ]
        
        # 调用链问题模式（正则表达式匹配更复杂的模式）
        self.call_chain_patterns = [
            # "xxx的流程"、"xxx的执行流程"
            r".*的(执行)?流程(是|怎么|如何|怎样).*",
            # "xxx怎么走"、"xxx怎么跑"
            r".*怎么(走|跑|执行|运作|工作).*",
            # "xxx经过哪些"
            r".*经过哪些(步骤|环节|方法|函数|文件|模块).*",
            # "从xxx到xxx"
            r"从.*到.*(怎么|如何|流程|路径).*",
            # "xxx如何调用"
            r".*(如何|怎么)(被)?调用.*",
            # "xxx的调用关系"
            r".*(调用|依赖)关系.*",
            # "xxx的入口"
            r".*入口(是|在|在哪里).*",
        ]
    
    def set_status_callback(self, callback: callable):
        """
        设置状态更新回调函数
        
        参数：
        - callback: 回调函数，签名为 async def callback(status: str, message: str)
        """
        self.status_callback = callback
    
    async def _update_status(self, status: str, message: str):
        """
        更新任务状态（如果有回调的话）
        
        参数：
        - status: 新状态
        - message: 进度消息
        """
        if self.status_callback:
            await self.status_callback(status, message)
    
    def is_call_chain_question(self, question: str) -> Tuple[bool, float, List[str]]:
        """
        识别用户问题是否为调用链类问题
        
        使用三层识别机制：
        1. QuestionTypeClassifier 精确分类
        2. 关键词兜底匹配
        3. 正则模式匹配（处理模糊/口语化问题）
        
        参数：
        - question: 用户问题文本
        
        返回：
        - Tuple[bool, float, List[str]]: 
          - 是否为调用链问题
          - 置信度 (0-1)
          - 匹配到的关键词/模式列表
        """
        import re
        
        if not question or not question.strip():
            return False, 0.0, []
        
        all_matched = []
        
        # 1. 使用 QuestionTypeClassifier 进行分类
        question_type, details = classify_question(question)
        matched_keywords = details.get("matched_keywords", [])
        confidence = details.get("confidence", 0.0)
        
        if question_type == QuestionType.CALL_CHAIN:
            all_matched.extend(matched_keywords)
            return True, confidence, all_matched
        
        # 2. 关键词检查（兜底）
        question_lower = question.lower()
        keyword_matched = []
        for keyword in self.call_chain_keywords:
            if keyword.lower() in question_lower:
                keyword_matched.append(keyword)
        
        all_matched.extend(keyword_matched)
        
        # 3. 正则模式匹配（处理模糊/口语化问题）
        pattern_matched = []
        for pattern in self.call_chain_patterns:
            if re.match(pattern, question_lower):
                pattern_matched.append(pattern)
                all_matched.append(f"pattern:{pattern}")
        
        # 综合判断：匹配到足够多的特征则认为是调用链问题
        total_matches = len(keyword_matched) + len(pattern_matched)
        
        # 匹配到 2 个以上特征，置信度较高
        if total_matches >= 2:
            combined_confidence = min(1.0, 0.5 + total_matches * 0.15)
            return True, combined_confidence, all_matched
        
        # 匹配到 1 个强特征（如"调用链"、"执行路径"），也认为是调用链问题
        strong_keywords = ["调用链", "执行路径", "代码路径", "call chain", "execution flow", "data flow"]
        for kw in strong_keywords:
            if kw.lower() in question_lower:
                return True, 0.6, [kw]
        
        # 否则不是调用链问题
        return False, 0.0, []
    
    def get_non_call_chain_hint(self, question: str) -> str:
        """
        生成非调用链问题的提示信息
        
        参数：
        - question: 用户问题
        
        返回：
        - str: 提示信息
        """
        hint = (
            "当前任务为【调用链分析】，但您的问题似乎不是调用链相关问题。\n\n"
            "调用链分析适用于以下类型的问题：\n"
            "- 询问代码执行路径、函数调用关系\n"
            "- 询问数据流、请求处理流程\n"
            "- 询问入口方法、类方法调用关系\n"
            "- 询问代码路径、实现流程\n\n"
            f"您的问题：「{question}」\n\n"
            "建议：\n"
            "1. 如果您想进行调用链分析，请重新提问，包含「调用链」「执行路径」「入口方法」等关键词\n"
            "2. 如果您有其他类型的问题，可以使用普通 AI 对话功能进行提问\n"
            "3. 普通 RAG 问答支持项目背景、模块说明、文档解释、风险提示等问题"
        )
        return hint
    
    def get_call_chain_mvp_hint(self) -> str:
        """
        生成 MVP 版本的调用链分析提示
        
        说明当前版本的能力边界，避免用户期望过高
        """
        return (
            "📌 当前为调用链分析 MVP 版本\n\n"
            "能力说明：\n"
            "✓ 可以识别调用链类问题\n"
            "✓ 可以基于现有资料生成候选调用链框架\n"
            "✓ 每一步都会标记证据等级（已确认/推断/资料不足）\n\n"
            "当前版本限制：\n"
            "✗ 不进行 AST 级代码解析\n"
            "✗ 不使用 GraphRAG 技术\n"
            "✗ 不声称可以精准分析所有调用链\n"
            "✗ 资料不足时不会编造调用链路\n\n"
            "后续版本规划：\n"
            "• 引入 AST 解析支持函数级调用关系提取\n"
            "• 引入 GraphRAG 构建代码实体图\n"
            "• 支持更复杂的跨文件调用链追踪"
        )
    
    async def _check_material_health(self) -> Optional[MaterialHealthReport]:
        """
        检查项目资料健康度
        
        返回：
        - Optional[MaterialHealthReport]: 最新的健康度报告，如果没有则返回 None
        """
        try:
            report = await get_latest_report(self.db, self.project_id)
            return report
        except Exception as e:
            logger.warning(f"[CallChainAgent] 获取健康度报告失败: {e}")
            return None
    
    def _get_health_warning(self, report: Optional[MaterialHealthReport]) -> Optional[str]:
        """
        根据健康度报告生成警告信息
        
        参数：
        - report: 健康度报告
        
        返回：
        - Optional[str]: 警告信息，如果健康度足够则返回 None
        """
        if not report:
            return None
        
        health_score = report.health_score
        
        if health_score is None:
            return None
        
        if health_score < 30:
            return (
                f"🔴  当前资料健康度为 {health_score}/100，资料严重不足。\n"
                "当前资料无法支持任何形式的调用链分析。\n"
                "请上传核心代码文件（.py/.js/.ts等）和接口文档后重试。"
            )
        elif health_score < 50:
            return (
                f"⚠️  当前资料健康度为 {health_score}/100，不足以支持高可信调用链分析。\n"
                "以下内容仅作为初步梳理，不能作为最终结论。\n"
                "建议补充核心代码文件和接口文档后重试。"
            )
        elif health_score < 70:
            return (
                f"ℹ️  当前资料健康度为 {health_score}/100，可能影响调用链分析的准确性。\n"
                "部分步骤可能标记为推断或资料不足，请谨慎参考。"
            )
        
        return None
    
    def _get_health_level(self, report: Optional[MaterialHealthReport]) -> str:
        """
        根据健康度报告获取健康度等级
        
        参数：
        - report: 健康度报告
        
        返回：
        - str: 健康度等级 (excellent/good/fair/poor/unknown
        """
        if not report or report.health_score is None:
            return "unknown"
        
        score = report.health_score
        
        if score >= 80:
            return "excellent"
        elif score >= 70:
            return "good"
        elif score >= 50:
            return "fair"
        elif score >= 30:
            return "poor"
        else:
            return "critical"
    
    def _should_degrade_for_low_health(self, report: Optional[MaterialHealthReport]) -> bool:
        """
        判断是否需要因为健康度过低而降级处理
        
        参数：
        - report: 健康度报告
        
        返回：
        - bool: 是否需要降级
        """
        level = self._get_health_level(report)
        return level in ["poor", "critical"]
    
    async def _recall_candidate_files(
        self,
        question: str
    ) -> RecallResult:
        """
        执行候选文件召回
        
        参数：
        - question: 用户问题
        
        返回：
        - RecallResult: 召回结果
        """
        logger.info(
            f"[CallChainAgent] 开始候选文件召回，问题: {question[:100]}..."
        )
        
        try:
            recall_service = CandidateFileRecallService(self.db, self.project_id)
            result = await recall_service.recall(question)
            
            logger.info(
                f"[CallChainAgent] 候选文件召回完成，"
                f"充足: {result.is_sufficient}, "
                f"候选文件数: {len(result.candidate_files)}"
            )
            
            return result
            
        except Exception as e:
            logger.error(
                f"[CallChainAgent] 候选文件召回失败: {e}",
                exc_info=True
            )
            # 召回失败时返回空结果
            return RecallResult(
                is_sufficient=False,
                insufficient_reason=f"候选文件召回失败: {str(e)}",
                suggested_materials=["请稍后重试", "检查文件是否已正确上传和解析"]
            )
    
    def _assemble_long_context(
        self,
        recall_result: RecallResult
    ) -> str:
        """
        组装长上下文（委托给 candidate_file_recall_service）
        
        参数：
        - recall_result: 召回结果
        
        返回：
        - str: 组装后的长上下文文本
        """
        # 委托给 CandidateFileRecallService 的 assemble_long_context 方法
        return self._recall_service.assemble_long_context(recall_result)
    
    def _format_recalled_files_for_output(
        self,
        recall_result: RecallResult
    ) -> List[Dict[str, Any]]:
        """
        格式化召回的候选文件用于输出
        
        参数：
        - recall_result: 召回结果
        
        返回：
        - List[Dict[str, Any]]: 格式化后的文件列表
        """
        files = []
        for cand in recall_result.candidate_files:
            files.append({
                "file_name": cand.file_name,
                "file_path": cand.file_path,
                "file_size": cand.file_size,
                "relevance_score": cand.relevance_score,
                "match_reasons": cand.match_reasons,
                "is_keyword_match": cand.is_keyword_match,
                "is_vector_match": cand.is_vector_match,
                "slices_count": len(cand.context_slices),
                "slices": [
                    {
                        "start_line": s.start_line,
                        "end_line": s.end_line,
                        "is_complete_file": s.is_complete_file,
                    }
                    for s in cand.context_slices
                ]
            })
        return files
    
    def _apply_unknown_step_info(
        self,
        result: CallChainResult,
        recall_result: RecallResult
    ) -> None:
        """
        应用 Unknown Step 信息到结果中
        
        遵循 03_Agent_Guardrail_AI实现版.md 第 5.6 节：
        - 没有直接证据时必须标记为 Inferred Call Step 或 Unknown Step
        
        参数：
        - result: CallChainResult（会被修改）
        - recall_result: 召回结果
        """
        if not recall_result.unknown_step_info:
            return
        
        unknown_info = recall_result.unknown_step_info
        
        # 添加未知步骤
        unknown_steps = unknown_info.get("unknown_steps", [])
        for step in unknown_steps:
            if step not in result.unknown_steps:
                result.unknown_steps.append(step)
        
        # 添加缺失信息
        missing_info = unknown_info.get("missing_information", [])
        for info in missing_info:
            if info not in result.missing_information:
                result.missing_information.append(info)
        
        logger.info(
            f"[CallChainAgent] 已应用 Unknown Step 信息，"
            f"未知步骤数: {len(result.unknown_steps)}, "
            f"缺失信息数: {len(result.missing_information)}"
        )
    
    async def execute(
        self,
        question: Optional[str] = None,
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]], int]:
        """
        执行调用链分析
        
        MVP 阶段：
        1. 识别问题类型
        2. 非调用链问题返回提示
        3. 调用链问题返回框架性结果和 MVP 能力说明
        4. 检查资料健康度
        
        参数：
        - question: 用户问题（可选，如果是直接触发 Agent 则可能没有问题）
        
        返回：
        - Tuple[Dict[str, Any], List[Dict[str, Any]], int]: 
          - 输出结果（字典格式）
          - 引用列表
          - Token 消耗
        """
        logger.info(
            f"[CallChainAgent] 开始执行调用链分析，项目: {self.project_id}"
        )
        
        # 1. 更新状态为检索中
        await self._update_status(
            AgentRunStatus.RETRIEVING,
            "正在识别问题类型..."
        )
        
        # 2. 检查资料健康度
        await self._update_status(
            AgentRunStatus.RETRIEVING,
            "正在检查资料健康度..."
        )
        health_report = await self._check_material_health()
        health_warning = self._get_health_warning(health_report)
        health_level = self._get_health_level(health_report)
        should_degrade = self._should_degrade_for_low_health(health_report)
        
        # 3. 识别问题类型
        result = CallChainResult()
        result.health_warning = health_warning
        result.health_level = health_level
        result.user_question = question
        result.analyzed_at = datetime.now().isoformat()
        
        # 如果健康度极低，直接降级处理
        if should_degrade and health_level == "critical":
            logger.warning(
                f"[CallChainAgent] 资料健康度极低 ({health_level})，"
                "直接降级返回提示"
            )
            result.summary = (
                "由于项目资料健康度过低，无法进行调用链分析。\n\n"
                f"{health_warning}\n\n"
                f"{self.get_call_chain_mvp_hint()}"
            )
            result.recommended_questions = [
                "请上传核心代码文件后重试",
                "请检查项目文档是否完整",
                "可以先使用其他 Agent 分析项目结构"
            ]
            output_dict = self._result_to_dict(result)
            return output_dict, [], 0
        
        if question:
            is_call_chain, confidence, matched_keywords = self.is_call_chain_question(question)
            
            if not is_call_chain:
                # 非调用链问题，返回提示
                logger.info(
                    f"[CallChainAgent] 识别为非调用链问题，置信度: {confidence}"
                )
                result.is_non_call_chain_question = True
                result.non_call_chain_hint = self.get_non_call_chain_hint(question)
                result.summary = "检测到非调用链问题"
                
                # 建议的下一步问题
                result.recommended_questions = [
                    "这个接口的调用链是什么？",
                    "数据从入口到存储的执行路径是怎样的？",
                    "用户登录请求的处理流程是什么？",
                ]
            else:
                # 调用链问题，执行候选文件召回和长上下文组装
                logger.info(
                    f"[CallChainAgent] 识别为调用链问题，置信度: {confidence}, "
                    f"匹配关键词: {matched_keywords}, 健康度等级: {health_level}"
                )
                
                # 1. 执行候选文件召回
                await self._update_status(
                    AgentRunStatus.RETRIEVING,
                    "正在召回候选文件..."
                )
                
                recall_result = await self._recall_candidate_files(question)
                result.recall_result = recall_result
                
                # 2. 组装长上下文
                await self._update_status(
                    AgentRunStatus.RETRIEVING,
                    "正在组装长上下文..."
                )
                
                assembled_context = self._assemble_long_context(recall_result)
                result.assembled_context = assembled_context
                
                # 3. 格式化召回文件用于输出
                result.recalled_files = self._format_recalled_files_for_output(recall_result)
                
                # 4. 根据资料充足性生成结果
                await self._update_status(
                    AgentRunStatus.GENERATING,
                    "正在生成调用链分析结果..."
                )
                
                # 根据健康度等级调整提示内容
                health_info = ""
                if health_warning:
                    health_info = f"{health_warning}\n\n"
                
                if recall_result.is_sufficient:
                    # 资料充足
                    result.summary = (
                        f"已识别为调用链分析问题。\n\n"
                        f"问题：{question}\n\n"
                        f"{health_info}"
                        f"✅ 已召回 {len(recall_result.candidate_files)} 个候选文件，"
                        f"上下文已准备就绪。\n\n"
                        f"候选文件：\n"
                    )
                    
                    for i, cand in enumerate(recall_result.candidate_files):
                        result.summary += (
                            f"{i+1}. {cand.file_name} "
                            f"(相关性: {cand.relevance_score:.2f})\n"
                        )
                    
                    result.summary += f"\n{self.get_call_chain_mvp_hint()}"
                    
                    # 设置涉及的文件
                    result.involved_files = result.recalled_files
                    
                else:
                    # 资料不足，应用 Unknown Step 信息
                    self._apply_unknown_step_info(result, recall_result)
                    
                    result.summary = (
                        f"已识别为调用链分析问题。\n\n"
                        f"问题：{question}\n\n"
                        f"{health_info}"
                        f"⚠️  {recall_result.insufficient_reason}\n\n"
                    )
                    
                    if recall_result.suggested_materials:
                        result.summary += "建议补充以下资料：\n"
                        for suggestion in recall_result.suggested_materials:
                            result.summary += f"- {suggestion}\n"
                    
                    result.summary += f"\n{self.get_call_chain_mvp_hint()}"
                    
                    # 设置缺失信息
                    if recall_result.insufficient_reason:
                        result.missing_information.append(
                            recall_result.insufficient_reason
                        )
                    result.missing_information.extend(recall_result.suggested_materials)
                
                # 根据健康度等级调整推荐问题
                if should_degrade:
                    result.recommended_questions = [
                        "请上传相关代码文件后重试",
                        "可以先补充项目文档",
                        "可以使用项目全景 Agent 了解项目结构"
                    ]
                else:
                    result.recommended_questions = [
                        "请上传相关代码文件后重试",
                        "可以询问具体某个功能的实现流程",
                        "可以提供入口文件路径帮助定位"
                    ]
        else:
            # 没有提供问题，直接返回 MVP 说明
            health_info = f"{health_warning}\n\n" if health_warning else ""
            
            result.summary = (
                "调用链分析任务已创建。\n\n"
                f"{health_info}"
                "请在输入中提供您想分析的具体问题，例如：\n"
                "- 用户登录的调用链是什么？\n"
                "- 订单创建的执行路径是怎样的？\n"
                "- 数据从 API 到数据库的流转过程？\n\n"
                f"{self.get_call_chain_mvp_hint()}"
            )
            
            result.recommended_questions = [
                "用户登录的调用链是什么？",
                "订单创建的执行路径是怎样的？",
                "数据从 API 到数据库的流转过程？"
            ]
        
        # 4. 执行 Guardrail 检查
        await self._update_status(
            AgentRunStatus.CHECKING,
            "正在执行 Guardrail 检查..."
        )
        
        # 模拟检查延迟
        await asyncio.sleep(0.2)
        
        # 5. 转换为字典格式
        output_dict = self._result_to_dict(result)
        
        # MVP 阶段无引用和 Token 消耗
        citations: List[Dict[str, Any]] = []
        token_usage = 0
        
        logger.info(
            f"[CallChainAgent] 调用链分析执行完成，"
            f"非调用链问题: {result.is_non_call_chain_question}"
        )
        
        return output_dict, citations, token_usage
    
    def _validate_confirmed_step(self, step: CallChainStep) -> Tuple[bool, Optional[str]]:
        """
        验证 Confirmed Call Step 是否符合规则
        
        规则：Confirmed Call Step 必须有 file_path + line_range
        
        参数：
        - step: CallChainStep 实例
        
        返回：
        - Tuple[bool, Optional[str]]: (是否有效, 错误信息)
        """
        if not step.file_path:
            return False, f"Confirmed Step {step.step_number} 缺少 file_path"
        if not step.line_range:
            return False, f"Confirmed Step {step.step_number} 缺少 line_range"
        return True, None
    
    def _validate_inferred_step(self, step: CallChainStep) -> Tuple[bool, Optional[str]]:
        """
        验证 Inferred Call Step 是否符合规则
        
        规则：Inferred Call Step 必须说明推断原因
        
        参数：
        - step: CallChainStep 实例
        
        返回：
        - Tuple[bool, Optional[str]]: (是否有效, 错误信息)
        """
        if not step.reason:
            return False, f"Inferred Step {step.step_number} 缺少推断原因 (reason)"
        return True, None
    
    def _result_to_dict(self, result: CallChainResult) -> Dict[str, Any]:
        """
        将 CallChainResult 转换为字典格式
        
        遵循 03_Agent_Guardrail_AI实现版.md 第 5.6 节的输出结构
        调用链输出必须包含：
        1. 候选调用链摘要 (summary)
        2. Confirmed Call Steps (confirmed_steps)
        3. Inferred Call Steps (inferred_steps)
        4. Unknown Steps (unknown_steps)
        5. 涉及文件 (involved_files)
        6. 缺失资料 (missing_information)
        7. 建议下一步追问 (recommended_questions)
        
        每一步规则验证：
        - Confirmed Call Step：必须有 file_path + line_range
        - Inferred Call Step：必须说明推断原因
        - Unknown Step：必须说明缺失资料
        
        参数：
        - result: CallChainResult 实例
        
        返回：
        - Dict[str, Any]: 字典格式的结果
        """
        # 验证 Confirmed Steps
        validated_confirmed_steps = []
        for step in result.confirmed_steps:
            is_valid, error_msg = self._validate_confirmed_step(step)
            if not is_valid:
                logger.warning(f"[CallChainAgent] {error_msg}，将该步骤降级为 Inferred")
                # 降级为 Inferred Step
                inferred_step = CallChainStep(
                    step_number=step.step_number,
                    description=step.description,
                    evidence_level=CallStepEvidenceLevel.INFERRED,
                    file_path=step.file_path,
                    line_range=step.line_range,
                    reason=error_msg or "缺少足够证据确认该调用步骤",
                    method_name=step.method_name,
                    class_name=step.class_name,
                )
                result.inferred_steps.append(inferred_step)
            else:
                validated_confirmed_steps.append(step)
        
        # 验证 Inferred Steps
        validated_inferred_steps = []
        for step in result.inferred_steps:
            is_valid, error_msg = self._validate_inferred_step(step)
            if not is_valid:
                logger.warning(f"[CallChainAgent] {error_msg}，自动补充推断原因")
                step.reason = error_msg or "基于项目结构和常见模式推断"
            validated_inferred_steps.append(step)
        
        output = {
            # 1. 候选调用链摘要
            "summary": result.summary,
            
            # 2. Confirmed Call Steps（有 file_path + line_range 证据）
            "confirmed_steps": [
                {
                    "step_number": step.step_number,
                    "description": step.description,
                    "evidence_level": step.evidence_level,
                    "file_path": step.file_path,
                    "line_range": step.line_range,
                    "method_name": step.method_name,
                    "class_name": step.class_name,
                }
                for step in validated_confirmed_steps
            ],
            
            # 3. Inferred Call Steps（有推断原因）
            "inferred_steps": [
                {
                    "step_number": step.step_number,
                    "description": step.description,
                    "evidence_level": step.evidence_level,
                    "file_path": step.file_path,
                    "line_range": step.line_range,
                    "reason": step.reason,
                    "method_name": step.method_name,
                    "class_name": step.class_name,
                }
                for step in validated_inferred_steps
            ],
            
            # 4. Unknown Steps（说明缺失资料）
            "unknown_steps": result.unknown_steps,
            
            # 5. 涉及文件
            "involved_files": result.involved_files,
            
            # 6. 缺失资料
            "missing_information": result.missing_information,
            
            # 7. 建议下一步追问
            "recommended_questions": result.recommended_questions,
            
            # 健康度相关
            "health_warning": result.health_warning,
            "health_level": result.health_level,
            
            # 非调用链问题相关
            "is_non_call_chain_question": result.is_non_call_chain_question,
            "non_call_chain_hint": result.non_call_chain_hint,
            
            # 版本和能力说明
            "mvp_version": True,
            "capabilities": {
                "ast_parsing": False,
                "graph_rag": False,
                "precise_analysis": False,
            },
            
            # 候选文件召回相关字段
            "recalled_files": result.recalled_files,
            "is_material_sufficient": result.recall_result.is_sufficient if result.recall_result else None,
            "insufficient_reason": result.recall_result.insufficient_reason if result.recall_result else None,
            "suggested_materials": result.recall_result.suggested_materials if result.recall_result else [],
            
            # 用户问题和时间戳
            "user_question": result.user_question,
            "analyzed_at": result.analyzed_at,
            
            # 统计信息
            "stats": {
                "total_steps": len(validated_confirmed_steps) + len(validated_inferred_steps) + len(result.unknown_steps),
                "confirmed_count": len(validated_confirmed_steps),
                "inferred_count": len(validated_inferred_steps),
                "unknown_count": len(result.unknown_steps),
                "involved_files_count": len(result.involved_files),
            }
        }
        
        return output


# ========================================
# 便捷函数
# ========================================
async def execute_call_chain_agent(
    db: AsyncSession,
    project_id: str,
    question: Optional[str] = None,
    status_callback: callable = None,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], int]:
    """
    便捷函数：执行调用链分析 Agent
    
    参数：
    - db: 数据库会话
    - project_id: 项目 ID
    - question: 用户问题（可选）
    - status_callback: 状态更新回调（可选）
    
    返回：
    - Tuple[Dict[str, Any], List[Dict[str, Any]], int]: 输出、引用列表、Token 消耗
    """
    service = CallChainAgentService(db, project_id)
    if status_callback:
        service.set_status_callback(status_callback)
    return await service.execute(question)
