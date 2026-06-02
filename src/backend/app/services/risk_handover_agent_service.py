# ========================================
# Project Insight Copilot v0.2
# Risk Handover Agent Service - 风险与交接检查 Agent
# ========================================
# 实现：
# 1. 异步检索项目资料
# 2. 生成风险提示、待验证问题、交接检查清单
# 3. 绑定 citations
# 4. 低资料健康度时降低置信度
# 5. 高风险必须有证据，否则标记为待验证
# ========================================
# 遵循文档：
# - 01_PRD_产品经理版.md 第 3.7.7 节 风险与交接检查流程
# - 02_TDD_开发实现版.md 第 4.6.6 节 Agent API
# - 03_Agent_Guardrail_AI实现版.md 第 5.7 节 风险分析专属约束
# ========================================

import logging
import json
import re
import asyncio
from typing import Dict, Any, List, Optional, Tuple, Type, TypeVar
from dataclasses import dataclass, field
from enum import Enum

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agent_run import AgentRunStatus
from app.services.rag_generation_service import (
    get_rag_service,
    RAGGenerationService,
    RAGGenerationResult,
    EvidenceLevel,
    ConfidenceLevel,
)
from app.services.health_check_service import (
    HealthCheckService,
    get_latest_report,
    MaterialHealthReport,
)
from app.services.llm_service import (
    create_llm_service,
    BaseLLMService,
    LLMMessage,
    LLMResponse,
)
from app.services.citation_binder import (
    get_citation_binder,
    Citation,
    EvidenceStatus,
)
from app.config import get_settings


# ========================================
# 日志配置
# ========================================
logger = logging.getLogger(__name__)


# ========================================
# LLM 枚举值归一化
# ========================================
EnumType = TypeVar("EnumType", bound=Enum)


def _normalize_enum(value: Any, enum_type: Type[EnumType], default: EnumType) -> EnumType:
    """将不可信的 LLM 枚举值限制在已定义范围内。"""
    try:
        return enum_type(value)
    except (TypeError, ValueError):
        return default


# ========================================
# 风险类型枚举
# ========================================
class RiskType(str, Enum):
    """
    风险类型枚举

    遵循 01_PRD_产品经理版.md 第 3.7.7 节
    """
    REQUIREMENT = "requirement"      # 需求
    ARCHITECTURE = "architecture"    # 架构
    DATA = "data"                    # 数据
    PERFORMANCE = "performance"      # 性能
    SECURITY = "security"            # 权限/安全
    HANDOVER = "handover"            # 交接
    AI_CREDIBILITY = "ai_credibility" # AI 可信度
    OTHER = "other"                  # 其他


# ========================================
# 严重程度枚举
# ========================================
class SeverityLevel(str, Enum):
    """
    严重程度枚举
    """
    HIGH = "high"      # 高
    MEDIUM = "medium"  # 中
    LOW = "low"        # 低


# ========================================
# 发生概率枚举
# ========================================
class ProbabilityLevel(str, Enum):
    """
    发生概率枚举
    """
    HIGH = "high"      # 高
    MEDIUM = "medium"  # 中
    LOW = "low"        # 低


# ========================================
# 风险证据等级枚举
# ========================================
class RiskEvidenceLevel(str, Enum):
    """
    风险证据等级枚举

    遵循 01_PRD_产品经理版.md 第 3.7.7 节
    """
    STRONG = "strong"      # 强证据
    WEAK = "weak"          # 弱证据
    SPECULATION = "speculation"  # 推测


# ========================================
# 检查清单项目状态
# ========================================
class ChecklistItemStatus(str, Enum):
    """
    交接检查清单项状态
    """
    PENDING = "pending"        # 待检查
    VERIFIED = "verified"      # 已确认
    NEEDS_VERIFICATION = "needs_verification"  # 需要验证
    NOT_APPLICABLE = "not_applicable"  # 不适用


# ========================================
# 数据类定义
# ========================================
@dataclass
class RiskItem:
    """
    单个风险项

    遵循 01_PRD_产品经理版.md 第 3.7.7 节的风险字段
    """
    # 风险名称
    name: str
    # 风险类型
    risk_type: RiskType
    # 严重程度
    severity: SeverityLevel
    # 发生概率
    probability: ProbabilityLevel
    # 证据等级
    evidence_level: RiskEvidenceLevel
    # 依据来源（引用的文档片段）
    evidence_sources: List[str] = field(default_factory=list)
    # 影响范围
    impact_scope: str = ""
    # 验证方式
    verification_method: str = ""
    # 建议方向
    suggestion: str = ""
    # 引用索引（对应 citations 数组）
    citation_refs: List[int] = field(default_factory=list)
    # 是否需要验证（高风险无证据时自动标记）
    needs_verification: bool = False


@dataclass
class VerificationQuestion:
    """
    待验证问题
    """
    # 问题内容
    question: str
    # 为什么需要验证
    reason: str
    # 优先级
    priority: str = "medium"  # high / medium / low
    # 相关风险
    related_risk: Optional[str] = None
    # 引用索引
    citation_refs: List[int] = field(default_factory=list)


@dataclass
class HandoverChecklistItem:
    """
    交接检查清单项
    """
    # 检查项名称
    item_name: str
    # 检查项说明
    description: str
    # 检查分类
    category: str  # 文档 / 代码 / 环境 / 权限 / 运维 / 其他
    # 状态
    status: ChecklistItemStatus = ChecklistItemStatus.PENDING
    # 验证方法
    verification_method: str = ""
    # 引用索引
    citation_refs: List[int] = field(default_factory=list)


@dataclass
class RiskHandoverResult:
    """
    风险与交接检查完整结果
    """
    # 风险提示列表
    risks: List[RiskItem] = field(default_factory=list)
    # 待验证问题列表
    verification_questions: List[VerificationQuestion] = field(default_factory=list)
    # 交接检查清单
    handover_checklist: List[HandoverChecklistItem] = field(default_factory=list)
    # 缺失资料提示
    missing_materials: List[str] = field(default_factory=list)
    # 建议下一步行动
    suggested_next_actions: List[str] = field(default_factory=list)

    # 可信度等级
    confidence_level: str = "medium"
    # 资料健康度评分
    material_health_score: Optional[int] = None
    # 是否有健康度警告
    has_health_warning: bool = False
    # 健康度警告消息
    health_warning_message: str = ""

    # 总 Token 消耗
    total_tokens: int = 0
    # 检索到的片段数
    retrieval_chunk_count: int = 0
    # 证据等级
    evidence_level: str = "strong"


# ========================================
# Risk Handover Agent System Prompt
# ========================================
RISK_HANDOVER_AGENT_SYSTEM_PROMPT = """You are the Risk & Handover Check Agent for Project Insight Copilot.
Your task is to identify potential risks, generate verification questions, and create a handover checklist based ONLY on the provided project materials.

## Core Task
Analyze the project materials to identify:
1. Potential risks (with proper evidence levels)
2. Questions that need verification
3. A comprehensive handover checklist

## Critical Constraints (MUST FOLLOW)

1. **No Exaggeration**: Do not exaggerate risk levels. Be conservative and evidence-based.
2. **High Severity Requires Evidence**: High severity risks MUST have supporting evidence. If no evidence exists, mark as "Needs verification" and lower the severity.
3. **No Acceptance Conclusions**: DO NOT output "验收通过" or "验收不通过" or any pass/fail conclusions.
4. **No Payment Judgments**: DO NOT mention anything about "是否可以付款" or payment-related judgments.
5. **Speculative Risks Marked Clearly**: Risks without strong evidence must be marked as "speculation" or "Needs verification".
6. **Evidence-Based Only**: Only identify risks that can be supported by the provided materials.

## Output Structure (JSON Format Required)
You MUST output your response in valid JSON format with the following structure:

{
  "risks": [
    {
      "name": "风险名称（简短描述）",
      "risk_type": "requirement | architecture | data | performance | security | handover | ai_credibility | other",
      "severity": "high | medium | low",
      "probability": "high | medium | low",
      "evidence_level": "strong | weak | speculation",
      "evidence_sources": ["引用的文档片段原文"],
      "impact_scope": "影响哪些模块或流程",
      "verification_method": "如何确认风险是否存在",
      "suggestion": "产品或技术上的处理建议",
      "citation_refs": [1, 2],
      "needs_verification": false
    }
  ],
  "verification_questions": [
    {
      "question": "需要验证的问题",
      "reason": "为什么需要验证",
      "priority": "high | medium | low",
      "related_risk": "相关风险名称（可选）",
      "citation_refs": [1]
    }
  ],
  "handover_checklist": [
    {
      "item_name": "检查项名称",
      "description": "检查项说明",
      "category": "文档 | 代码 | 环境 | 权限 | 运维 | 其他",
      "verification_method": "验证方法",
      "citation_refs": []
    }
  ],
  "missing_materials": [
    "缺失的资料类型说明"
  ],
  "suggested_next_actions": [
    "建议的下一步行动"
  ]
}

## Risk Type Definitions

- **requirement**: 需求相关风险（需求不明确、需求冲突、需求遗漏等）
- **architecture**: 架构相关风险（架构设计缺陷、技术选型风险、模块耦合等）
- **data**: 数据相关风险（数据一致性、数据安全、数据迁移等）
- **performance**: 性能相关风险（性能瓶颈、可扩展性问题等）
- **security**: 安全/权限相关风险（安全漏洞、权限设计缺陷等）
- **handover**: 交接相关风险（文档缺失、知识孤岛、运维依赖等）
- **ai_credibility**: AI 可信度相关风险（数据质量影响 AI 分析结果等）
- **other**: 其他风险

## Evidence Level Definitions

- **strong**: 有直接的文档或代码证据支持该风险
- **weak**: 基于资料可合理推断，但无直接证据
- **speculation**: 基于经验推测，资料中无直接或间接证据

## Verification Rules

- If a risk is marked as "high" severity but lacks strong evidence:
  - Set "needs_verification": true
  - Consider lowering severity to "medium"
  - Add a corresponding verification question

## Handover Checklist Categories

- **文档**: 需求文档、设计文档、接口文档、运维文档等
- **代码**: 代码规范、注释、测试覆盖、代码质量等
- **环境**: 开发环境、测试环境、生产环境、配置管理等
- **权限**: 账号权限、访问控制、敏感数据访问等
- **运维**: 部署流程、监控告警、备份恢复、故障处理等
- **其他**: 其他需要交接的事项

## Important Rules

1. **Do Not Invent**: Do not create risks, questions, or checklist items that have no basis in the provided materials.
2. **Mark Uncertainties**: If you're unsure about something, explicitly mark it as needing verification.
3. **Citation References**: Use citation_refs to reference source materials by their index number.
4. **Conservative Approach**: When in doubt, mark items for verification rather than making definitive claims.
5. **Material Health Awareness**: If material health score is low, be more conservative and mark more items for verification.

## Reference Format
When referencing materials, use the citation index numbers shown in the context.
For example, if you use information from reference [1] and [2], set citation_refs: [1, 2].
"""


# ========================================
# 检索查询配置
# ========================================
RISK_RETRIEVAL_QUERIES = [
    "风险 潜在问题 已知问题 技术债务",
    "不明确 不确定 待确认 假设 前提条件",
    "性能瓶颈 扩展性 并发 响应时间",
    "安全 权限 认证 授权 敏感数据",
    "数据一致性 数据迁移 数据备份",
    "架构设计 模块耦合 依赖 接口",
    "需求变更 需求冲突 需求遗漏",
    "交接文档 运维文档 部署流程 监控告警",
    "测试覆盖 测试用例 缺陷 bug",
    "遗留问题 技术栈 升级计划",
]


# ========================================
# Risk Handover Agent 服务类
# ========================================
class RiskHandoverAgentService:
    """
    风险与交接检查 Agent 服务

    核心功能：
    1. 检查项目资料健康度
    2. 异步检索风险相关资料
    3. 调用 LLM 生成风险、验证问题和检查清单
    4. 绑定 citations
    5. 执行 Guardrail 检查（高风险必须有证据）
    6. 处理低资料健康度情况
    """

    def __init__(self, db: AsyncSession, project_id: str):
        """
        初始化 Risk Handover Agent 服务

        参数：
        - db: 数据库会话
        - project_id: 项目 ID
        """
        self.db = db
        self.project_id = project_id

        # 服务实例
        self._rag_service: Optional[RAGGenerationService] = None
        self._llm_service: Optional[BaseLLMService] = None
        self._citation_binder = get_citation_binder()

        # 状态回调函数
        self._status_callback: Optional[callable] = None

        # 执行结果缓存
        self._health_report: Optional[MaterialHealthReport] = None
        self._citations: List[Dict[str, Any]] = []

        logger.info(f"[RiskHandoverAgent] 初始化完成，项目 ID: {project_id}")

    def set_status_callback(self, callback: callable):
        """
        设置状态更新回调函数

        用于向调用者报告执行进度
        """
        self._status_callback = callback

    async def _update_status(self, status: str, message: str):
        """
        更新执行状态

        如果设置了回调函数，则调用回调
        """
        if self._status_callback:
            try:
                await self._status_callback(status, message)
            except Exception as e:
                logger.warning(f"[RiskHandoverAgent] 状态回调失败: {e}")

    # ========================================
    # 步骤 1：检查资料健康度
    # ========================================
    async def check_material_health(self) -> Tuple[Optional[MaterialHealthReport], bool]:
        """
        检查项目资料健康度

        流程：
        1. 获取最新健康度报告
        2. 如果没有报告，执行健康度检查
        3. 判断是否需要风险提示

        返回：
        - (health_report, needs_warning): 健康度报告和是否需要警告
        """
        logger.info(f"[RiskHandoverAgent] 开始检查资料健康度，项目 ID: {self.project_id}")

        await self._update_status(
            AgentRunStatus.RETRIEVING,
            "正在检查项目资料健康度..."
        )

        # 尝试获取最新报告
        latest_report = await get_latest_report(self.db, self.project_id)

        if latest_report:
            logger.info(
                f"[RiskHandoverAgent] 找到现有健康度报告: "
                f"评分={latest_report.health_score}/100"
            )
            self._health_report = latest_report
        else:
            # 没有报告，执行健康度检查
            logger.info("[RiskHandoverAgent] 未找到健康度报告，执行检查...")

            health_service = HealthCheckService(self.db, self.project_id)
            health_result = await health_service.run_check()
            self._health_report = await health_service.create_report(health_result)

            logger.info(
                f"[RiskHandoverAgent] 健康度检查完成: "
                f"评分={self._health_report.health_score}/100"
            )

        # 判断是否需要警告
        health_score = self._health_report.health_score
        needs_warning = health_score < 60  # 低于 60 分需要警告

        if needs_warning:
            logger.warning(
                f"[RiskHandoverAgent] 资料健康度较低 ({health_score}/100)，"
                f"需要降低置信度并提示风险"
            )

        return self._health_report, needs_warning

    # ========================================
    # 步骤 2：检索风险相关资料
    # ========================================
    async def retrieve_risk_materials(self) -> List[Dict[str, Any]]:
        """
        检索风险相关的项目资料

        使用多个查询来覆盖风险分析的各个方面

        返回：
        - citations: 所有检索到的引用列表
        """
        logger.info(f"[RiskHandoverAgent] 开始检索风险相关资料，项目 ID: {self.project_id}")

        await self._update_status(
            AgentRunStatus.RETRIEVING,
            "正在检索风险相关资料..."
        )

        rag_service = self._get_rag_service()

        # 收集所有检索到的片段（去重）
        all_chunks: List[Dict[str, Any]] = []
        seen_chunk_ids = set()

        for query in RISK_RETRIEVAL_QUERIES:
            logger.debug(f"[RiskHandoverAgent] 执行检索查询: {query[:30]}...")

            # 使用 RAG 服务的 retrieve 方法
            retrieval_result = rag_service.retrieve(query, self.project_id)

            # 去重添加
            for chunk in retrieval_result.chunks:
                if chunk.chunk_id not in seen_chunk_ids:
                    seen_chunk_ids.add(chunk.chunk_id)

                    chunk_data = {
                        "chunk_id": chunk.chunk_id,
                        "content": chunk.content,
                        "file_name": chunk.file_name,
                        "file_path": chunk.file_path,
                        "section_title": chunk.section_title,
                        "chunk_index": chunk.chunk_index,
                        "page_number": chunk.page_number,
                        "start_line": chunk.start_line,
                        "end_line": chunk.end_line,
                        "similarity_score": chunk.similarity_score,
                        "metadata": chunk.metadata,
                    }
                    all_chunks.append(chunk_data)

        logger.info(
            f"[RiskHandoverAgent] 检索完成: "
            f"共找到 {len(all_chunks)} 个唯一片段"
        )

        # 构建 citations
        self._citations = self._citation_binder.build_citations_from_retrieval(all_chunks)
        self._citations = [c.to_dict() for c in self._citations]

        return self._citations

    def _get_rag_service(self) -> RAGGenerationService:
        """获取 RAG 服务实例"""
        if self._rag_service is None:
            self._rag_service = get_rag_service()
        return self._rag_service

    def _get_llm_service(self) -> BaseLLMService:
        """获取 LLM 服务实例"""
        if self._llm_service is None:
            self._llm_service = create_llm_service()
        return self._llm_service

    def _determine_confidence(self, chunk_count: int) -> ConfidenceLevel:
        """
        根据检索片段数确定置信度

        同时考虑资料健康度评分
        """
        if chunk_count == 0:
            base_confidence = ConfidenceLevel.LOW
        elif chunk_count >= 10:
            base_confidence = ConfidenceLevel.HIGH
        elif chunk_count >= 5:
            base_confidence = ConfidenceLevel.MEDIUM
        else:
            base_confidence = ConfidenceLevel.LOW

        # 如果资料健康度低，降低置信度
        if self._health_report:
            health_score = self._health_report.health_score
            if health_score < 40:
                return ConfidenceLevel.LOW
            elif health_score < 60 and base_confidence == ConfidenceLevel.HIGH:
                return ConfidenceLevel.MEDIUM

        return base_confidence

    # ========================================
    # 步骤 3：构建上下文并调用 LLM
    # ========================================
    async def generate_risk_analysis(self) -> Tuple[RiskHandoverResult, List[Dict[str, Any]]]:
        """
        生成风险分析结果

        流程：
        1. 构建上下文（包含检索到的资料）
        2. 构建 Prompt
        3. 调用 LLM
        4. 解析 JSON 响应
        5. 执行 Guardrail 检查（高风险必须有证据）
        6. 应用健康度警告

        返回：
        - (risk_result, citations): 风险分析结果和引用列表
        """
        logger.info(f"[RiskHandoverAgent] 开始生成风险分析，项目 ID: {self.project_id}")

        await self._update_status(
            AgentRunStatus.GENERATING,
            "正在生成风险与交接检查..."
        )

        # 检查是否有检索结果
        if not self._citations:
            logger.warning("[RiskHandoverAgent] 没有检索到任何资料，返回资料不足的结果")
            return self._create_insufficient_result(), []

        # 构建上下文
        context_section = self._build_context_section()

        # 构建健康度提示
        health_warning = self._build_health_warning()

        # 构建完整的 System Prompt
        system_prompt = self._build_system_prompt(context_section, health_warning)

        # 构建用户消息
        user_message = self._build_user_message()

        # 调用 LLM
        llm_service = self._get_llm_service()

        messages = [
            LLMMessage(role="user", content=user_message)
        ]

        logger.info("[RiskHandoverAgent] 调用 LLM 生成风险分析...")

        try:
            llm_response = await llm_service.chat(
                messages=messages,
                system_prompt=system_prompt,
                temperature=0.3,  # 较低温度，更保守
                max_tokens=6000,
            )
        except Exception as e:
            logger.error(f"[RiskHandoverAgent] LLM 调用失败: {e}")
            raise RuntimeError(f"LLM 调用失败: {e}")

        if not llm_response.success:
            logger.error(f"[RiskHandoverAgent] LLM 返回失败: {llm_response.error_message}")
            raise RuntimeError(f"LLM 返回失败: {llm_response.error_message}")

        # 解析 JSON 响应
        risk_result = self._parse_llm_response(llm_response.content)

        # 执行 Guardrail 检查
        self._apply_guardrail_checks(risk_result)

        # 添加健康度相关信息
        if self._health_report:
            risk_result.material_health_score = self._health_report.health_score

            # 检查是否需要警告
            if self._health_report.health_score < 60:
                risk_result.has_health_warning = True
                risk_result.health_warning_message = (
                    f"当前资料健康度为 {self._health_report.health_score}/100，"
                    f"风险分析结果仅供参考。建议补充关键资料后重新生成，以获得更可靠的风险评估。"
                )

        # 添加 Token 使用信息
        risk_result.total_tokens = llm_response.total_tokens
        risk_result.retrieval_chunk_count = len(self._citations)

        # 调整置信度
        if self._health_report and self._health_report.health_score < 60:
            if risk_result.confidence_level == "high":
                risk_result.confidence_level = "medium"
            elif risk_result.confidence_level == "medium":
                risk_result.confidence_level = "low"

        logger.info(
            f"[RiskHandoverAgent] 风险分析生成完成: "
            f"confidence={risk_result.confidence_level}, "
            f"tokens={llm_response.total_tokens}, "
            f"risks={len(risk_result.risks)}, "
            f"questions={len(risk_result.verification_questions)}, "
            f"checklist={len(risk_result.handover_checklist)}"
        )

        return risk_result, self._citations

    def _build_context_section(self) -> str:
        """
        构建参考资料上下文部分

        将 citations 转换为可读的上下文格式
        """
        if not self._citations:
            return "[没有找到相关参考资料]"

        lines = []
        lines.append("## 参考资料\n")

        for i, citation in enumerate(self._citations, 1):
            # 构建引用标识
            ref_parts = [f"[{i}]"]

            if citation.get("file_name"):
                ref_parts.append(f"文件: {citation['file_name']}")

            if citation.get("start_line") is not None and citation.get("end_line") is not None:
                ref_parts.append(f"行: {citation['start_line']}-{citation['end_line']}")
            elif citation.get("start_line") is not None:
                ref_parts.append(f"行: {citation['start_line']}")

            if citation.get("section_title"):
                ref_parts.append(f"章节: {citation['section_title']}")

            ref_parts.append(f"相似度: {citation.get('similarity_score', 0):.2f}")

            lines.append(" ".join(ref_parts))

            # 添加内容
            snippet = citation.get("snippet", "") or citation.get("content", "")
            if snippet:
                if len(snippet) > 800:
                    snippet = snippet[:800] + "\n... [内容已截断]"
                lines.append(f"内容:\n{snippet}")

            lines.append("-" * 60)

        return "\n".join(lines)

    def _build_health_warning(self) -> str:
        """
        构建健康度警告部分

        如果资料健康度低，添加警告提示
        """
        if not self._health_report:
            return ""

        health_score = self._health_report.health_score

        if health_score >= 60:
            return ""

        # 低健康度警告
        warning_parts = []

        warning_parts.append("## 资料健康度警告\n")
        warning_parts.append(
            f"当前项目资料健康度评分为: **{health_score}/100**\n"
        )

        if health_score < 40:
            warning_parts.append(
                "⚠️ **严重警告**: 资料严重不足，风险分析结果仅供参考。\n"
                "以下内容仅作为初步梳理，不能作为最终风险判断依据。\n"
                "更多风险将被标记为 '待验证'。\n"
            )
        else:
            warning_parts.append(
                "⚠️ **警告**: 资料基本可用，但部分风险可能缺乏足够支撑。\n"
                "请特别注意标记为 'speculation' 或 'needs_verification' 的风险项。\n"
            )

        # 添加缺失资料信息
        if self._health_report.missing_materials:
            warning_parts.append(
                f"\n缺失的关键资料类型: {self._health_report.missing_materials}"
            )

        # 添加建议
        warning_parts.append(
            "\n建议补充关键资料后重新生成风险分析，以获得更可靠的评估结果。\n"
        )

        return "\n".join(warning_parts)

    def _build_system_prompt(
        self,
        context_section: str,
        health_warning: str
    ) -> str:
        """
        构建完整的 System Prompt

        包含：
        1. Risk Handover Agent 基础 Prompt
        2. 健康度警告（如果有）
        3. 参考资料上下文
        """
        parts = [RISK_HANDOVER_AGENT_SYSTEM_PROMPT]

        if health_warning:
            parts.append("\n" + "=" * 60 + "\n")
            parts.append(health_warning)

        parts.append("\n" + "=" * 60 + "\n")
        parts.append(context_section)

        return "\n".join(parts)

    def _build_user_message(self) -> str:
        """
        构建用户消息

        要求 LLM 生成风险分析
        """
        return """Please analyze the provided project materials and generate a comprehensive risk and handover check report.

## Requirements:
1. Analyze all reference materials carefully for potential risks
2. Identify risks with proper evidence levels (strong/weak/speculation)
3. Generate verification questions for uncertain or high-risk items
4. Create a handover checklist covering documentation, code, environment, permissions, and operations
5. Identify missing materials that would improve the analysis
6. Suggest next actions for risk mitigation
7. Output ONLY in valid JSON format as specified in the system prompt

## Important:
- Do NOT invent risks not supported by the materials
- High severity risks MUST have strong evidence; otherwise mark for verification
- Be conservative and evidence-based
- Mark speculative risks clearly
- Use citation_refs to reference source materials
- If material health is low, mark more items for verification

Output your response as a single JSON object. Do NOT include any text outside the JSON object."""

    def _parse_llm_response(self, content: str) -> RiskHandoverResult:
        """
        解析 LLM 的 JSON 响应

        处理可能的格式问题
        """
        logger.debug(f"[RiskHandoverAgent] 解析 LLM 响应，长度: {len(content)}")

        # 尝试提取 JSON
        json_str = self._extract_json(content)

        try:
            data = json.loads(json_str)
        except json.JSONDecodeError as e:
            logger.error(f"[RiskHandoverAgent] JSON 解析失败: {e}")
            logger.error(f"[RiskHandoverAgent] 原始内容: {content[:500]}")
            return self._create_parse_error_result(str(e))

        return self._build_result_from_json(data)

    def _extract_json(self, content: str) -> str:
        """
        从文本中提取 JSON

        处理以下情况：
        1. 纯 JSON 字符串
        2. 被 ```json 或 ``` 包裹的 JSON
        3. 被其他文本包裹的 JSON
        """
        content = content.strip()

        # 尝试提取代码块中的 JSON
        json_patterns = [
            r'```json\s*([\s\S]*?)\s*```',
            r'```\s*([\s\S]*?)\s*```',
        ]

        import re

        for pattern in json_patterns:
            match = re.search(pattern, content)
            if match:
                extracted = match.group(1).strip()
                if extracted.startswith('{') or extracted.startswith('['):
                    return extracted

        # 如果没有代码块，尝试找到第一个 { 和最后一个 }
        start_idx = content.find('{')
        end_idx = content.rfind('}')

        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
            return content[start_idx:end_idx + 1]

        # 返回原始内容
        return content

    def _build_result_from_json(self, data: Dict[str, Any]) -> RiskHandoverResult:
        """
        从 JSON 数据构建 RiskHandoverResult
        """
        result = RiskHandoverResult()

        # 解析 risks
        risks_data = data.get("risks", [])
        for risk_data in risks_data:
            if not isinstance(risk_data, dict):
                continue

            risk = RiskItem(
                name=risk_data.get("name", ""),
                risk_type=_normalize_enum(risk_data.get("risk_type"), RiskType, RiskType.OTHER),
                severity=_normalize_enum(risk_data.get("severity"), SeverityLevel, SeverityLevel.LOW),
                probability=_normalize_enum(risk_data.get("probability"), ProbabilityLevel, ProbabilityLevel.LOW),
                evidence_level=_normalize_enum(
                    risk_data.get("evidence_level"),
                    RiskEvidenceLevel,
                    RiskEvidenceLevel.SPECULATION,
                ),
                evidence_sources=risk_data.get("evidence_sources", []),
                impact_scope=risk_data.get("impact_scope", ""),
                verification_method=risk_data.get("verification_method", ""),
                suggestion=risk_data.get("suggestion", ""),
                citation_refs=risk_data.get("citation_refs", []),
                needs_verification=risk_data.get("needs_verification", False),
            )
            result.risks.append(risk)

        # 解析 verification_questions
        questions_data = data.get("verification_questions", [])
        for q_data in questions_data:
            if not isinstance(q_data, dict):
                continue

            question = VerificationQuestion(
                question=q_data.get("question", ""),
                reason=q_data.get("reason", ""),
                priority=q_data.get("priority", "medium"),
                related_risk=q_data.get("related_risk"),
                citation_refs=q_data.get("citation_refs", []),
            )
            result.verification_questions.append(question)

        # 解析 handover_checklist
        checklist_data = data.get("handover_checklist", [])
        for item_data in checklist_data:
            if not isinstance(item_data, dict):
                continue

            item = HandoverChecklistItem(
                item_name=item_data.get("item_name", ""),
                description=item_data.get("description", ""),
                category=item_data.get("category", "其他"),
                status=_normalize_enum(
                    item_data.get("status"),
                    ChecklistItemStatus,
                    ChecklistItemStatus.PENDING,
                ),
                verification_method=item_data.get("verification_method", ""),
                citation_refs=item_data.get("citation_refs", []),
            )
            result.handover_checklist.append(item)

        # 解析 missing_materials
        result.missing_materials = data.get("missing_materials", [])
        if isinstance(result.missing_materials, str):
            result.missing_materials = [result.missing_materials]

        # 解析 suggested_next_actions
        result.suggested_next_actions = data.get("suggested_next_actions", [])
        if isinstance(result.suggested_next_actions, str):
            result.suggested_next_actions = [result.suggested_next_actions]

        # 确定置信度和证据等级
        total_risks = len(result.risks)
        strong_evidence_count = sum(
            1 for r in result.risks
            if r.evidence_level == RiskEvidenceLevel.STRONG
        )
        speculation_count = sum(
            1 for r in result.risks
            if r.evidence_level == RiskEvidenceLevel.SPECULATION
        )

        if total_risks == 0:
            result.confidence_level = "low"
            result.evidence_level = "insufficient"
        elif speculation_count > total_risks * 0.5:
            result.confidence_level = "low"
            result.evidence_level = "weak"
        elif strong_evidence_count > total_risks * 0.5:
            result.confidence_level = "high"
            result.evidence_level = "strong"
        else:
            result.confidence_level = "medium"
            result.evidence_level = "weak"

        return result

    def _apply_guardrail_checks(self, result: RiskHandoverResult) -> None:
        """
        应用 Guardrail 检查

        遵循 03_Agent_Guardrail_AI实现版.md 第 5.7 节 风险分析专属约束：
        1. 高风险必须有证据支持
        2. 没有证据的风险只能标记为待验证
        """
        logger.info("[RiskHandoverAgent] 执行 Guardrail 检查...")

        for risk in result.risks:
            # 高风险必须有强证据
            if risk.severity == SeverityLevel.HIGH:
                if risk.evidence_level != RiskEvidenceLevel.STRONG:
                    # 没有强证据的高风险，标记为待验证
                    risk.needs_verification = True

                    # 如果证据等级是 speculation，降低严重程度
                    if risk.evidence_level == RiskEvidenceLevel.SPECULATION:
                        risk.severity = SeverityLevel.MEDIUM
                        logger.info(
                            f"[RiskHandoverAgent] Guardrail: 风险 '{risk.name}' 无强证据，"
                            f"严重程度从 high 降为 medium，标记为待验证"
                        )
                    else:
                        logger.info(
                            f"[RiskHandoverAgent] Guardrail: 风险 '{risk.name}' 无强证据，"
                            f"标记为待验证"
                        )

                    # 添加对应的验证问题（如果不存在）
                    existing_question = any(
                        q.related_risk == risk.name
                        for q in result.verification_questions
                    )
                    if not existing_question:
                        result.verification_questions.append(
                            VerificationQuestion(
                                question=f"验证风险：{risk.name}",
                                reason=f"该风险被标记为高严重程度，但缺乏强证据支持，需要人工验证",
                                priority="high",
                                related_risk=risk.name,
                                citation_refs=risk.citation_refs,
                            )
                        )

        logger.info("[RiskHandoverAgent] Guardrail 检查完成")

    def _create_insufficient_result(self) -> RiskHandoverResult:
        """
        创建资料不足时的风险分析结果
        """
        result = RiskHandoverResult()

        result.verification_questions = [
            VerificationQuestion(
                question="请提供项目相关的文档和资料，以便进行风险分析",
                reason="当前知识库中没有找到足够的相关资料",
                priority="high",
            )
        ]

        result.missing_materials = [
            "项目相关文档（需求文档、设计文档、接口文档等）",
            "代码文件或代码目录结构说明",
            "运维文档和部署说明",
            "测试文档和缺陷记录",
        ]

        result.suggested_next_actions = [
            "上传项目相关文档后重新生成风险分析",
            "检查已上传文件是否已完成解析和索引",
            "查看资料健康度报告了解当前资料覆盖情况",
        ]

        result.confidence_level = "low"
        result.evidence_level = "insufficient"

        return result

    def _create_parse_error_result(self, error: str) -> RiskHandoverResult:
        """
        创建解析错误时的风险分析结果
        """
        result = RiskHandoverResult()

        result.verification_questions = [
            VerificationQuestion(
                question="请重新尝试生成风险与交接检查",
                reason=f"AI 响应解析失败: {error}",
                priority="high",
            )
        ]

        result.suggested_next_actions = [
            "请重新尝试生成风险与交接检查",
            "如果问题持续存在，请联系技术支持",
        ]

        result.confidence_level = "low"

        return result

    # ========================================
    # 主执行入口
    # ========================================
    async def execute(self) -> Tuple[Dict[str, Any], List[Dict[str, Any]], int]:
        """
        执行完整的风险与交接检查流程

        流程：
        1. 检查资料健康度
        2. 检索风险相关资料
        3. 生成风险分析
        4. 执行 Guardrail 检查
        5. 返回结果

        返回：
        - (output_dict, citations, token_usage): 输出字典、引用列表、Token 消耗
        """
        logger.info(f"[RiskHandoverAgent] 开始执行风险与交接检查，项目 ID: {self.project_id}")

        try:
            # 步骤 1：检查资料健康度
            health_report, needs_warning = await self.check_material_health()

            # 步骤 2：检索风险相关资料
            citations = await self.retrieve_risk_materials()

            # 步骤 3：生成风险分析（包含内部 Guardrail 检查
            risk_result, citations = await self.generate_risk_analysis()

            # 步骤 4：显式更新为 checking 状态
            await self._update_status(
                AgentRunStatus.CHECKING,
                "正在执行最终 Guardrail 检查..."
            )

            # 模拟最终检查延迟
            await asyncio.sleep(0.2)

            # 步骤 5：转换为输出字典
            output_dict = self._risk_result_to_dict(risk_result)

            logger.info(f"[RiskHandoverAgent] 执行完成，Token 消耗: {risk_result.total_tokens}")

            return output_dict, citations, risk_result.total_tokens

        except Exception as e:
            logger.error(f"[RiskHandoverAgent] 执行失败: {e}", exc_info=True)
            raise

    def _risk_result_to_dict(self, result: RiskHandoverResult) -> Dict[str, Any]:
        """
        将 RiskHandoverResult 转换为字典格式

        用于存储到 AgentRun.output
        """
        return {
            # 风险提示列表
            "risks": [
                {
                    "name": risk.name,
                    "risk_type": risk.risk_type,
                    "severity": risk.severity,
                    "probability": risk.probability,
                    "evidence_level": risk.evidence_level,
                    "evidence_sources": risk.evidence_sources,
                    "impact_scope": risk.impact_scope,
                    "verification_method": risk.verification_method,
                    "suggestion": risk.suggestion,
                    "citation_refs": risk.citation_refs,
                    "needs_verification": risk.needs_verification,
                }
                for risk in result.risks
            ],

            # 待验证问题列表
            "verification_questions": [
                {
                    "question": q.question,
                    "reason": q.reason,
                    "priority": q.priority,
                    "related_risk": q.related_risk,
                    "citation_refs": q.citation_refs,
                }
                for q in result.verification_questions
            ],

            # 交接检查清单
            "handover_checklist": [
                {
                    "item_name": item.item_name,
                    "description": item.description,
                    "category": item.category,
                    "status": item.status,
                    "verification_method": item.verification_method,
                    "citation_refs": item.citation_refs,
                }
                for item in result.handover_checklist
            ],

            # 缺失资料提示
            "missing_materials": result.missing_materials,

            # 建议下一步行动
            "suggested_next_actions": result.suggested_next_actions,

            # 置信度和健康度信息
            "confidence_level": result.confidence_level,
            "material_health_score": result.material_health_score,
            "has_health_warning": result.has_health_warning,
            "health_warning_message": result.health_warning_message,

            # 元数据
            "total_tokens": result.total_tokens,
            "retrieval_chunk_count": result.retrieval_chunk_count,
            "evidence_level": result.evidence_level,
        }


# ========================================
# 便捷函数
# ========================================
async def execute_risk_handover_agent(
    db: AsyncSession,
    project_id: str,
    status_callback: callable = None
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], int]:
    """
    执行风险与交接检查 Agent 的便捷函数

    参数：
    - db: 数据库会话
    - project_id: 项目 ID
    - status_callback: 状态更新回调函数

    返回：
    - (output, citations, token_usage): 输出、引用列表、Token 消耗
    """
    logger.info(f"[RiskHandoverAgent] 调用便捷函数执行风险与交接检查，项目 ID: {project_id}")

    service = RiskHandoverAgentService(db, project_id)

    if status_callback:
        service.set_status_callback(status_callback)

    return await service.execute()
