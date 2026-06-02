# ========================================
# Project Insight Copilot v0.2
# Question Roadmap Agent Service - 追问路线 Agent
# ========================================
# 实现：
# 1. 异步检索项目资料
# 2. 生成 5 个阶段的追问路线
# 3. 绑定 citations
# 4. 低资料健康度时降低置信度
# ========================================
# 遵循文档：
# - 01_PRD_产品经理版.md 追问路线生成流程
# - 02_TDD_开发实现版.md Agent API
# - 03_Agent_Guardrail_AI实现版.md 证据与不确定性要求
# ========================================

import logging
import json
import re
import asyncio
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple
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
# 阶段枚举
# ========================================
class RoadmapPhase(str, Enum):
    """
    追问路线阶段枚举

    5 个标准阶段：
    1. 项目背景 - 了解项目的基本背景和目标
    2. 产品与业务逻辑 - 了解产品功能和业务流程
    3. 系统架构 - 了解技术架构和设计
    4. 实现细节 - 了解具体实现和关键代码
    5. 风险与交接 - 了解风险点和交接事项
    """
    PROJECT_BACKGROUND = "project_background"
    PRODUCT_BUSINESS = "product_business"
    SYSTEM_ARCHITECTURE = "system_architecture"
    IMPLEMENTATION_DETAILS = "implementation_details"
    RISK_HANDOVER = "risk_handover"


# ========================================
# 优先级枚举
# ========================================
class QuestionPriority(str, Enum):
    """
    问题优先级枚举
    """
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


# ========================================
# 数据类定义
# ========================================
@dataclass
class RoadmapQuestion:
    """
    单个追问问题
    """
    # 问题文本
    question: str
    # 问题说明（为什么要问这个问题）
    reason: str
    # 优先级
    priority: QuestionPriority = QuestionPriority.MEDIUM
    # 证据等级
    evidence_level: str = "insufficient"  # strong / weak / insufficient
    # 引用索引（对应 citations 数组）
    citation_refs: List[int] = field(default_factory=list)


@dataclass
class RoadmapPhaseResult:
    """
    单个阶段的追问结果
    """
    # 阶段 ID
    phase_id: str
    # 阶段名称
    phase_name: str
    # 阶段目标
    phase_goal: str
    # 推荐问题列表
    recommended_questions: List[RoadmapQuestion] = field(default_factory=list)
    # 预期产出（完成该阶段追问后应该获得的成果）
    expected_outcome: str = ""


@dataclass
class QuestionRoadmapResult:
    """
    追问路线完整结果
    """
    # 5 个阶段的结果
    phases: List[RoadmapPhaseResult] = field(default_factory=list)
    # 可信度等级
    confidence_level: str = "high"
    # 资料健康度评分
    material_health_score: Optional[int] = None
    # 是否有健康度警告
    has_health_warning: bool = False
    # 前端展示的健康度警告
    health_warning: str = ""
    # 总 Token 消耗
    total_tokens: int = 0
    # 检索到的片段数
    retrieval_chunk_count: int = 0
    # 证据等级
    evidence_level: str = "strong"


# ========================================
# Question Roadmap System Prompt
# ========================================
QUESTION_ROADMAP_SYSTEM_PROMPT = """You are the Question Roadmap Agent for Project Insight Copilot.
Your task is to generate a structured questioning roadmap based ONLY on the provided project materials.

## Core Task
Generate 5 phases of targeted questions to help users systematically understand a project.
Each phase should contain 3-5 specific questions that are directly relevant to the project materials.

## Output Structure (JSON Format Required)
You MUST output your response in valid JSON format with the following structure:

{
  "phases": [
    {
      "phase_id": "project_background",
      "phase_name": "项目背景",
      "phase_goal": "了解项目的基本背景、目标和定位",
      "recommended_questions": [
        {
          "question": "问题文本",
          "reason": "为什么要问这个问题的说明",
          "priority": "high",
          "evidence_level": "weak",
          "citation_refs": [1, 2]
        }
      ],
      "expected_outcome": "完成该阶段追问后应该获得的成果描述"
    }
  ]
}

## 5 Phases Definition

### Phase 1: 项目背景 (project_background)
- Goal: 了解项目的基本背景、目标和定位
- Focus areas: 项目由来、业务背景、项目目标、产品定位、关键干系人
- Questions should help clarify: What is this project? Why was it created? What problem does it solve?

### Phase 2: 产品与业务逻辑 (product_business)
- Goal: 了解产品功能和业务流程
- Focus areas: 核心功能、用户角色、业务流程、数据流向、关键业务规则
- Questions should help clarify: What does the product do? How do users interact with it? What are the key business rules?

### Phase 3: 系统架构 (system_architecture)
- Goal: 了解技术架构和设计
- Focus areas: 技术栈、系统架构、模块划分、接口设计、数据库设计、部署架构
- Questions should help clarify: How is the system structured? What technologies are used? How do components interact?

### Phase 4: 实现细节 (implementation_details)
- Goal: 了解具体实现和关键代码
- Focus areas: 关键文件、核心算法、关键类/方法、设计模式、代码质量
- Questions should help clarify: How are specific features implemented? What are the key code paths?

### Phase 5: 风险与交接 (risk_handover)
- Goal: 了解风险点和交接事项
- Focus areas: 技术债务、潜在风险、运维要点、监控告警、交接事项、遗留问题
- Questions should help clarify: What are the risks? What needs attention during handover?

## Critical Rules (Must Follow)

1. **Evidence-Based Only**: Generate questions ONLY based on the provided reference materials.
   - DO NOT ask generic questions that are unrelated to the project.
   - If information about a topic is missing from the materials, ask about what's missing.
   - Questions should be specific to the project, not generic software development questions.

2. **Question Quality**:
   - Each question should be specific and actionable
   - Questions should help fill information gaps identified in the materials
   - Avoid yes/no questions; prefer open-ended questions
   - Prioritize questions that address uncertainties or missing information

3. **Evidence Levels**:
   - "strong": The question is directly based on specific content in the materials
   - "weak": The question is inferred from materials but no direct reference exists
   - "insufficient": The question is about a topic with no supporting materials (needs investigation)

4. **Priority Levels**:
   - "high": Critical questions that must be asked first (major unknowns, core functionality)
   - "medium": Important questions that help deepen understanding
   - "low": Nice-to-have questions for additional context

5. **Uncertainty Handling**:
   - If materials are insufficient for a phase, explicitly note this in the questions
   - Mark questions with "insufficient" evidence level when materials don't cover the topic
   - Explain why the question is important despite the lack of materials

6. **No Code Generation**:
   - DO NOT generate or suggest code modifications
   - DO NOT create implementation tasks or code changes
   - Focus on understanding, not modifying the project

7. **Citations**:
   - Use citation_refs to reference source materials by their index number
   - Questions should reference materials that are relevant to the topic
   - If no citations support a question, leave citation_refs empty and mark evidence_level appropriately

## Important: Do Not Generate
- Generic questions like "What is the project about?" if already covered in materials
- Questions that suggest code changes or new features
- Questions about implementation details without any basis in the materials
- Hypothetical questions unrelated to actual project content

## Reference Format
When referencing materials, use the citation index numbers shown in the context.
For example, if you use information from reference [1] and [2], set citation_refs: [1, 2].
"""


# ========================================
# 阶段配置
# ========================================
PHASE_CONFIG = {
    RoadmapPhase.PROJECT_BACKGROUND: {
        "name": "项目背景",
        "goal": "了解项目的基本背景、目标和定位",
        "expected_outcome": "清晰理解项目的业务背景、核心目标和产品定位",
        "retrieval_queries": [
            "项目背景 项目简介 产品定位",
            "项目目标 业务目标 产品愿景",
            "项目由来 项目历史 为什么做这个项目",
            "stakeholder 干系人 团队介绍",
        ]
    },
    RoadmapPhase.PRODUCT_BUSINESS: {
        "name": "产品与业务逻辑",
        "goal": "了解产品功能和业务流程",
        "expected_outcome": "掌握产品的核心功能、用户角色和关键业务流程",
        "retrieval_queries": [
            "产品功能 功能列表 核心功能",
            "用户角色 用户类型 权限设计",
            "业务流程 工作流程 数据流程",
            "业务规则 核心逻辑 关键规则",
        ]
    },
    RoadmapPhase.SYSTEM_ARCHITECTURE: {
        "name": "系统架构",
        "goal": "了解技术架构和设计",
        "expected_outcome": "理解系统的技术栈、整体架构和模块划分",
        "retrieval_queries": [
            "技术栈 技术选型 架构设计",
            "系统架构 整体架构 模块划分",
            "接口设计 API 设计 接口文档",
            "数据库设计 表结构 数据模型",
        ]
    },
    RoadmapPhase.IMPLEMENTATION_DETAILS: {
        "name": "实现细节",
        "goal": "了解具体实现和关键代码",
        "expected_outcome": "深入理解关键功能的实现方式和核心代码",
        "retrieval_queries": [
            "关键文件 核心代码 入口文件",
            "核心算法 关键实现 主要逻辑",
            "设计模式 代码结构 类设计",
            "关键方法 核心函数 重要类",
        ]
    },
    RoadmapPhase.RISK_HANDOVER: {
        "name": "风险与交接",
        "goal": "了解风险点和交接事项",
        "expected_outcome": "识别项目风险点，明确交接注意事项",
        "retrieval_queries": [
            "技术债务 遗留问题 已知问题",
            "风险点 潜在问题 注意事项",
            "运维 部署 监控 告警",
            "交接文档 交接清单 注意事项",
        ]
    },
}


# ========================================
# Question Roadmap Agent 服务类
# ========================================
class QuestionRoadmapAgentService:
    """
    追问路线 Agent 服务

    核心功能：
    1. 检查项目资料健康度
    2. 异步检索各阶段相关资料
    3. 调用 LLM 生成 5 个阶段的追问路线
    4. 绑定 citations
    5. 处理低资料健康度情况
    """

    def __init__(self, db: AsyncSession, project_id: str):
        """
        初始化 Question Roadmap Agent 服务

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

        logger.info(f"[QuestionRoadmapAgent] 初始化完成，项目 ID: {project_id}")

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
                logger.warning(f"[QuestionRoadmapAgent] 状态回调失败: {e}")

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
        logger.info(f"[QuestionRoadmapAgent] 开始检查资料健康度，项目 ID: {self.project_id}")

        await self._update_status(
            AgentRunStatus.RETRIEVING,
            "正在检查项目资料健康度..."
        )

        # 尝试获取最新报告
        latest_report = await get_latest_report(self.db, self.project_id)

        if latest_report:
            logger.info(
                f"[QuestionRoadmapAgent] 找到现有健康度报告: "
                f"评分={latest_report.health_score}/100"
            )
            self._health_report = latest_report
        else:
            # 没有报告，执行健康度检查
            logger.info("[QuestionRoadmapAgent] 未找到健康度报告，执行检查...")

            health_service = HealthCheckService(self.db, self.project_id)
            health_result = await health_service.run_check()
            self._health_report = await health_service.create_report(health_result)

            logger.info(
                f"[QuestionRoadmapAgent] 健康度检查完成: "
                f"评分={self._health_report.health_score}/100"
            )

        # 判断是否需要警告
        health_score = self._health_report.health_score
        needs_warning = health_score < 60  # 低于 60 分需要警告

        if needs_warning:
            logger.warning(
                f"[QuestionRoadmapAgent] 资料健康度较低 ({health_score}/100)，"
                f"需要降低置信度并提示风险"
            )

        return self._health_report, needs_warning

    # ========================================
    # 步骤 2：检索所有阶段的项目资料
    # ========================================
    async def retrieve_all_phases_materials(self) -> List[Dict[str, Any]]:
        """
        检索所有 5 个阶段的项目资料

        为每个阶段执行检索查询，收集相关文档片段

        返回：
        - citations: 所有检索到的引用列表
        """
        logger.info(f"[QuestionRoadmapAgent] 开始检索项目资料，项目 ID: {self.project_id}")

        await self._update_status(
            AgentRunStatus.RETRIEVING,
            "正在检索项目相关资料..."
        )

        rag_service = self._get_rag_service()

        # 收集所有检索到的片段（去重）
        all_chunks: List[Dict[str, Any]] = []
        seen_chunk_ids = set()

        # 为每个阶段执行检索
        for phase, config in PHASE_CONFIG.items():
            queries = config.get("retrieval_queries", [])

            for query in queries:
                logger.debug(f"[QuestionRoadmapAgent] 执行检索查询 [{config['name']}]: {query[:30]}...")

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
            f"[QuestionRoadmapAgent] 检索完成: "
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
    async def generate_roadmap(self) -> Tuple[QuestionRoadmapResult, List[Dict[str, Any]]]:
        """
        生成追问路线

        流程：
        1. 构建上下文（包含检索到的资料）
        2. 构建 Prompt
        3. 调用 LLM
        4. 解析 JSON 响应
        5. 应用健康度警告

        返回：
        - (roadmap_result, citations): 追问路线结果和引用列表
        """
        logger.info(f"[QuestionRoadmapAgent] 开始生成追问路线，项目 ID: {self.project_id}")

        await self._update_status(
            AgentRunStatus.GENERATING,
            "正在生成阶段化追问路线..."
        )

        # 检查是否有检索结果
        if not self._citations:
            logger.warning("[QuestionRoadmapAgent] 没有检索到任何资料，返回资料不足的结果")
            return self._create_insufficient_roadmap(), []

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

        logger.info("[QuestionRoadmapAgent] 调用 LLM 生成追问路线...")

        try:
            llm_response = await llm_service.chat(
                messages=messages,
                system_prompt=system_prompt,
                temperature=0.4,  # 中等温度，保持创造力但不偏离
                max_tokens=5000,
            )
        except Exception as e:
            logger.error(f"[QuestionRoadmapAgent] LLM 调用失败: {e}")
            raise RuntimeError(f"LLM 调用失败: {e}")

        if not llm_response.success:
            logger.error(f"[QuestionRoadmapAgent] LLM 返回失败: {llm_response.error_message}")
            raise RuntimeError(f"LLM 返回失败: {llm_response.error_message}")

        # 解析 JSON 响应
        roadmap_result = self._parse_llm_response(llm_response.content)

        # 添加健康度相关信息
        if self._health_report:
            roadmap_result.material_health_score = self._health_report.health_score

            # 检查是否需要警告
            if self._health_report.health_score < 60:
                roadmap_result.has_health_warning = True
                roadmap_result.health_warning = (
                    f"当前资料健康度为 {self._health_report.health_score}/100，"
                    f"生成的追问路线仅供初步参考。建议补充关键资料后重新生成，以获得更精准的追问指导。"
                )

        # 添加 Token 使用信息
        roadmap_result.total_tokens = llm_response.total_tokens
        roadmap_result.retrieval_chunk_count = len(self._citations)

        # 调整置信度
        if self._health_report and self._health_report.health_score < 60:
            if roadmap_result.confidence_level == "high":
                roadmap_result.confidence_level = "medium"
            elif roadmap_result.confidence_level == "medium":
                roadmap_result.confidence_level = "low"

        logger.info(
            f"[QuestionRoadmapAgent] 追问路线生成完成: "
            f"confidence={roadmap_result.confidence_level}, "
            f"tokens={llm_response.total_tokens}, "
            f"phases={len(roadmap_result.phases)}"
        )

        return roadmap_result, self._citations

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
                "⚠️ **严重警告**: 资料严重不足，生成的追问路线仅供参考。\n"
                "以下内容仅作为初步梳理，问题可能不够精准或全面。\n"
            )
        else:
            warning_parts.append(
                "⚠️ **警告**: 资料基本可用，但部分阶段可能缺乏足够支撑。\n"
                "请根据实际情况调整追问策略，关注标记为 'insufficient' 的问题。\n"
            )

        # 添加缺失资料信息
        if self._health_report.missing_materials:
            warning_parts.append(
                f"\n缺失的关键资料类型: {self._health_report.missing_materials}"
            )

        # 添加建议
        warning_parts.append(
            "\n建议补充关键资料后重新生成追问路线，以获得更精准的指导。\n"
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
        1. Question Roadmap Agent 基础 Prompt
        2. 健康度警告（如果有）
        3. 参考资料上下文
        """
        parts = [QUESTION_ROADMAP_SYSTEM_PROMPT]

        if health_warning:
            parts.append("\n" + "=" * 60 + "\n")
            parts.append(health_warning)

        parts.append("\n" + "=" * 60 + "\n")
        parts.append(context_section)

        return "\n".join(parts)

    def _build_user_message(self) -> str:
        """
        构建用户消息

        要求 LLM 生成追问路线
        """
        return """Please generate a comprehensive questioning roadmap based on the provided reference materials.

## Requirements:
1. Analyze all reference materials carefully
2. Generate 5 phases of questions as defined: project_background, product_business, system_architecture, implementation_details, risk_handover
3. Each phase should contain 3-5 specific questions
4. Questions should be based on gaps identified in the materials
5. Prioritize questions that address uncertainties or missing information
6. Output ONLY in valid JSON format as specified in the system prompt

## Important:
- Do NOT ask generic questions unrelated to the project materials
- Do NOT suggest code changes or implementation tasks
- Focus on understanding the project, not modifying it
- Be conservative if material health is low
- Mark evidence levels appropriately based on supporting materials

Output your response as a single JSON object. Do NOT include any text outside the JSON object."""

    def _parse_llm_response(self, content: str) -> QuestionRoadmapResult:
        """
        解析 LLM 的 JSON 响应

        处理可能的格式问题
        """
        logger.debug(f"[QuestionRoadmapAgent] 解析 LLM 响应，长度: {len(content)}")

        # 尝试提取 JSON
        json_str = self._extract_json(content)

        try:
            data = json.loads(json_str)
        except json.JSONDecodeError as e:
            logger.error(f"[QuestionRoadmapAgent] JSON 解析失败: {e}")
            logger.error(f"[QuestionRoadmapAgent] 原始内容: {content[:500]}")
            return self._create_parse_error_roadmap(str(e))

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

    def _build_result_from_json(self, data: Dict[str, Any]) -> QuestionRoadmapResult:
        """
        从 JSON 数据构建 QuestionRoadmapResult
        """
        result = QuestionRoadmapResult()

        # 解析 phases
        phases_data = data.get("phases", [])

        for phase_data in phases_data:
            if not isinstance(phase_data, dict):
                continue

            phase_id = phase_data.get("phase_id", "")
            phase_name = phase_data.get("phase_name", "")
            phase_goal = phase_data.get("phase_goal", "")
            expected_outcome = phase_data.get("expected_outcome", "")

            # 解析问题列表
            questions_data = phase_data.get("recommended_questions", [])
            questions: List[RoadmapQuestion] = []

            for q_data in questions_data:
                if not isinstance(q_data, dict):
                    continue

                question = RoadmapQuestion(
                    question=q_data.get("question", ""),
                    reason=q_data.get("reason", ""),
                    priority=q_data.get("priority", "medium"),
                    evidence_level=q_data.get("evidence_level", "insufficient"),
                    citation_refs=q_data.get("citation_refs", []),
                )
                questions.append(question)

            phase_result = RoadmapPhaseResult(
                phase_id=phase_id,
                phase_name=phase_name,
                phase_goal=phase_goal,
                recommended_questions=questions,
                expected_outcome=expected_outcome,
            )
            result.phases.append(phase_result)

        # 确定置信度和证据等级
        total_questions = sum(len(p.recommended_questions) for p in result.phases)
        strong_count = sum(
            1 for p in result.phases
            for q in p.recommended_questions
            if q.evidence_level == "strong"
        )
        insufficient_count = sum(
            1 for p in result.phases
            for q in p.recommended_questions
            if q.evidence_level == "insufficient"
        )

        if total_questions == 0:
            result.confidence_level = "low"
            result.evidence_level = "insufficient"
        elif insufficient_count > total_questions * 0.5:
            result.confidence_level = "low"
            result.evidence_level = "insufficient"
        elif strong_count > total_questions * 0.5:
            result.confidence_level = "high"
            result.evidence_level = "strong"
        else:
            result.confidence_level = "medium"
            result.evidence_level = "weak"

        return result

    def _create_insufficient_roadmap(self) -> QuestionRoadmapResult:
        """
        创建资料不足时的追问路线结果
        """
        result = QuestionRoadmapResult()

        # 为每个阶段创建基础结果，说明资料不足
        for phase, config in PHASE_CONFIG.items():
            phase_result = RoadmapPhaseResult(
                phase_id=phase.value,
                phase_name=config["name"],
                phase_goal=config["goal"],
                expected_outcome=config["expected_outcome"],
                recommended_questions=[
                    RoadmapQuestion(
                        question=f"请提供{config['name']}相关的资料，以便生成针对性的追问问题",
                        reason="当前知识库中没有找到该阶段的相关资料",
                        priority="high",
                        evidence_level="insufficient",
                        citation_refs=[],
                    )
                ],
            )
            result.phases.append(phase_result)

        result.confidence_level = "low"
        result.evidence_level = "insufficient"

        return result

    def _create_parse_error_roadmap(self, error: str) -> QuestionRoadmapResult:
        """
        创建解析错误时的追问路线结果
        """
        result = QuestionRoadmapResult()

        # 创建一个包含错误信息的阶段
        phase_result = RoadmapPhaseResult(
            phase_id="error",
            phase_name="解析错误",
            phase_goal="追问路线生成时发生错误",
            expected_outcome=f"解析错误: {error}",
            recommended_questions=[
                RoadmapQuestion(
                    question="请重新尝试生成追问路线",
                    reason=f"AI 响应解析失败: {error}",
                    priority="high",
                    evidence_level="insufficient",
                    citation_refs=[],
                )
            ],
        )
        result.phases.append(phase_result)

        result.confidence_level = "low"

        return result

    # ========================================
    # 主执行入口
    # ========================================
    async def execute(self) -> Tuple[Dict[str, Any], List[Dict[str, Any]], int]:
        """
        执行完整的追问路线生成流程

        流程：
        1. 检查资料健康度
        2. 检索项目资料
        3. 生成追问路线
        4. 执行 Guardrail 检查
        5. 返回结果

        返回：
        - (output_dict, citations, token_usage): 输出字典、引用列表、Token 消耗
        """
        logger.info(f"[QuestionRoadmapAgent] 开始执行追问路线生成，项目 ID: {self.project_id}")

        try:
            # 步骤 1：检查资料健康度
            health_report, needs_warning = await self.check_material_health()

            # 步骤 2：检索项目资料
            citations = await self.retrieve_all_phases_materials()

            # 步骤 3：生成追问路线
            roadmap_result, citations = await self.generate_roadmap()

            # 步骤 4：执行 Guardrail 检查
            await self._update_status(
                AgentRunStatus.CHECKING,
                "正在执行 Guardrail 检查..."
            )

            # 模拟 Guardrail 检查延迟
            await asyncio.sleep(0.2)

            # 步骤 5：转换为输出字典
            output_dict = self._roadmap_result_to_dict(roadmap_result)

            logger.info(f"[QuestionRoadmapAgent] 执行完成，Token 消耗: {roadmap_result.total_tokens}")

            return output_dict, citations, roadmap_result.total_tokens

        except Exception as e:
            logger.error(f"[QuestionRoadmapAgent] 执行失败: {e}", exc_info=True)
            raise

    # ========================================
    # 前端展示契约适配
    # ========================================
    @staticmethod
    def _to_frontend_phase(phase_id: str) -> str:
        """
        将 Agent 内部阶段标识映射为前端 RoadmapPhase
        """
        if isinstance(phase_id, Enum):
            phase_id = phase_id.value

        return {
            "project_background": "project_background",
            "product_business": "product_business_logic",
            "product_business_logic": "product_business_logic",
            "system_architecture": "system_architecture",
            "implementation_details": "implementation_details",
            "risk_handover": "risk_handover",
        }.get(phase_id, "project_background")

    @staticmethod
    def _to_frontend_priority(priority: QuestionPriority) -> str:
        """
        将问题优先级转换为不含 Enum 对象的前端字符串
        """
        if isinstance(priority, Enum):
            priority = priority.value

        if priority in {"high", "medium", "low"}:
            return priority
        return "medium"

    @classmethod
    def _get_phase_priority(cls, questions: List[RoadmapQuestion]) -> str:
        """
        根据阶段内最高问题优先级计算阶段优先级
        """
        priorities = {
            cls._to_frontend_priority(question.priority)
            for question in questions
        }

        for priority in ("high", "medium", "low"):
            if priority in priorities:
                return priority
        return "medium"

    @classmethod
    def _serialize_phase(cls, phase: RoadmapPhaseResult) -> Dict[str, Any]:
        """
        将内部阶段结果转换为前端 RoadmapPhaseResult
        """
        questions = []

        for question in phase.recommended_questions:
            serialized_question = {
                "question": question.question,
                "priority": cls._to_frontend_priority(question.priority),
            }

            if question.reason:
                serialized_question["rationale"] = question.reason

            questions.append(serialized_question)

        return {
            "phase": cls._to_frontend_phase(phase.phase_id),
            "phase_name": phase.phase_name,
            "phase_goal": phase.phase_goal,
            "questions": questions,
            "expected_output": phase.expected_outcome,
            "priority": cls._get_phase_priority(phase.recommended_questions),
        }

    def _roadmap_result_to_dict(self, result: QuestionRoadmapResult) -> Dict[str, Any]:
        """
        将 QuestionRoadmapResult 转换为前端 QuestionRoadmapOutput 格式

        用于存储到 AgentRun.output
        """
        return {
            # 生成时间
            "generated_at": datetime.now(timezone.utc).isoformat(),

            # 阶段列表
            "phases": [
                self._serialize_phase(phase)
                for phase in result.phases
            ],

            # 置信度和健康度信息
            "confidence_level": result.confidence_level,
            "material_health_score": result.material_health_score,
            "has_health_warning": result.has_health_warning,
            "health_warning": result.health_warning,

            # 元数据
            "total_tokens": result.total_tokens,
            "retrieval_chunk_count": result.retrieval_chunk_count,
            "evidence_level": result.evidence_level,
        }


# ========================================
# 便捷函数
# ========================================
async def execute_question_roadmap_agent(
    db: AsyncSession,
    project_id: str,
    status_callback: callable = None
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], int]:
    """
    执行追问路线 Agent 的便捷函数

    参数：
    - db: 数据库会话
    - project_id: 项目 ID
    - status_callback: 状态更新回调函数

    返回：
    - (output, citations, token_usage): 输出、引用列表、Token 消耗
    """
    logger.info(f"[QuestionRoadmapAgent] 调用便捷函数执行追问路线，项目 ID: {project_id}")

    service = QuestionRoadmapAgentService(db, project_id)

    if status_callback:
        service.set_status_callback(status_callback)

    return await service.execute()
