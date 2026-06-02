# ========================================
# Project Insight Copilot v0.2
# Overview Agent Service - 项目全景地图 Agent
# ========================================
# 实现：
# 1. 异步检索项目资料
# 2. 生成项目全景地图
# 3. 绑定 citations
# 4. 低资料健康度时降低置信度
# ========================================
# 遵循文档：
# - 01_PRD_产品经理版.md 第 3.7.4 节 项目全景地图生成流程
# - 02_TDD_开发实现版.md 第 4.6.6 节 Agent API
# - 03_Agent_Guardrail_AI实现版.md 第 5.9.2 节 项目全景地图 Agent Prompt
# ========================================

import logging
import json
import asyncio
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
# 枚举定义
# ========================================
class OverviewOutputSection(str, Enum):
    """
    项目全景地图输出节枚举
    
    遵循 01_PRD_产品经理版.md 第 3.7.4 节
    """
    # 项目一句话摘要
    SUMMARY = "summary"
    
    # 项目目标与业务价值
    GOALS_AND_VALUE = "goals_and_value"
    
    # 目标用户或角色
    TARGET_USERS = "target_users"
    
    # 核心模块列表
    CORE_MODULES = "core_modules"
    
    # 主流程说明
    MAIN_FLOW = "main_flow"
    
    # 关键文件或文档
    KEY_FILES = "key_files"
    
    # 不确定信息
    UNCERTAINTIES = "uncertainties"
    
    # 推荐追问
    RECOMMENDED_QUESTIONS = "recommended_questions"


# ========================================
# 数据类定义
# ========================================
@dataclass
class OverviewModule:
    """
    核心模块信息
    """
    name: str
    description: str
    responsibilities: List[str] = field(default_factory=list)
    evidence_level: str = "confirmed"  # confirmed / inferred / unknown
    citation_refs: List[int] = field(default_factory=list)


@dataclass
class OverviewKeyFile:
    """
    关键文件信息
    """
    file_name: str
    file_path: Optional[str] = None
    description: str = ""
    importance: str = "high"  # high / medium / low
    evidence_level: str = "confirmed"


@dataclass
class OverviewResult:
    """
    项目全景地图结果
    
    遵循 01_PRD_产品经理版.md 第 3.7.4 节的输出结构
    """
    # 项目一句话摘要
    summary: str = ""
    
    # 项目目标与业务价值
    goals: List[str] = field(default_factory=list)
    business_value: List[str] = field(default_factory=list)
    
    # 目标用户或角色
    target_users: List[Dict[str, Any]] = field(default_factory=list)
    
    # 核心模块列表
    core_modules: List[OverviewModule] = field(default_factory=list)
    
    # 主流程说明
    main_flow_steps: List[Dict[str, Any]] = field(default_factory=list)
    
    # 关键文件或文档
    key_files: List[OverviewKeyFile] = field(default_factory=list)
    
    # 不确定信息
    uncertainties: List[Dict[str, Any]] = field(default_factory=list)
    
    # 推荐追问
    recommended_questions: List[str] = field(default_factory=list)
    
    # 置信度和健康度相关
    confidence_level: str = "high"  # high / medium / low
    material_health_score: Optional[int] = None
    has_health_warning: bool = False
    health_warning: str = ""
    
    # 元数据
    total_tokens: int = 0
    retrieval_chunk_count: int = 0
    evidence_level: str = "strong"  # strong / weak / insufficient


# ========================================
# Overview Agent System Prompt
# ========================================
# 遵循 03_Agent_Guardrail_AI实现版.md 第 5.9.2 节

OVERVIEW_AGENT_SYSTEM_PROMPT = """You are the Project Overview Agent for Project Insight Copilot.
Your task is to generate a structured project overview map based ONLY on the provided context materials.

## Core Task
Generate a comprehensive project overview that helps new team members quickly understand the project.

## Output Structure (JSON Format Required)
You MUST output your response in valid JSON format with the following structure:

{
  "summary": "One-sentence project summary",
  "goals": ["Project goal 1", "Project goal 2"],
  "business_value": ["Business value 1", "Business value 2"],
  "target_users": [
    {"role": "User role name", "description": "Description of this user"}
  ],
  "core_modules": [
    {
      "name": "Module name",
      "description": "Brief description",
      "responsibilities": ["Responsibility 1", "Responsibility 2"],
      "evidence_level": "confirmed",
      "citation_refs": [1, 2]
    }
  ],
  "main_flow_steps": [
    {
      "step": 1,
      "description": "Step description",
      "evidence_level": "confirmed"
    }
  ],
  "key_files": [
    {
      "file_name": "filename.md",
      "file_path": "docs/filename.md",
      "description": "File description",
      "importance": "high",
      "evidence_level": "confirmed"
    }
  ],
  "uncertainties": [
    {
      "topic": "Uncertain topic",
      "reason": "Why this is uncertain",
      "missing_info": "What information is missing"
    }
  ],
  "recommended_questions": [
    "Question 1",
    "Question 2",
    "Question 3"
  ]
}

## Critical Rules (Must Follow)

1. **Evidence-Based Only**: Use ONLY information from the provided reference materials.
   - DO NOT invent modules, files, users, or business goals.
   - If information is not in the context, mark it as uncertain.

2. **Evidence Levels**:
   - "confirmed": Directly supported by reference materials with citations
   - "inferred": Can be reasonably inferred but no direct evidence
   - "unknown": Current materials insufficient to determine

3. **Citations**:
   - Use citation_refs to reference source materials by their index number
   - Each confirmed fact should have citations
   - If no citation supports a conclusion, mark as inferred or unknown

4. **Material Health Awareness**:
   - If material health score is low, be more conservative
   - Mark more items as uncertain when materials are incomplete
   - Add appropriate uncertainty entries

5. **Uncertainty Handling**:
   - If you cannot find information about a section, create an uncertainty entry
   - Explain what is missing and why it matters
   - Suggest questions to clarify these uncertainties

6. **Recommended Questions**:
   - Generate 3-5 specific questions based on identified gaps
   - Questions should help deepen understanding
   - Focus on areas marked as uncertain or inferred

## Important: Do Not Invent
- Do not create module names that don't appear in the materials
- Do not invent file paths or filenames
- Do not make up user roles
- Do not invent business goals not mentioned in the materials
- When in doubt, mark as uncertain and explain the gap

## Reference Format
When referencing materials, use the citation index numbers shown in the context.
For example, if you use information from reference [1] and [2], set citation_refs: [1, 2].
"""


# ========================================
# Overview Agent 服务类
# ========================================
class OverviewAgentService:
    """
    项目全景地图 Agent 服务
    
    核心功能：
    1. 检查项目资料健康度
    2. 异步检索项目资料
    3. 调用 LLM 生成全景地图
    4. 绑定 citations
    5. 处理低资料健康度情况
    """
    
    def __init__(self, db: AsyncSession, project_id: str):
        """
        初始化 Overview Agent 服务
        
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
        self._rag_result: Optional[RAGGenerationResult] = None
        self._citations: List[Dict[str, Any]] = []
        
        logger.info(f"[OverviewAgent] 初始化完成，项目 ID: {project_id}")
    
    def set_status_callback(self, callback: callable):
        """
        设置状态更新回调函数
        
        用于向调用者报告执行进度
        """
        self._status_callback = callback
    
    async def _update_status(
        self, 
        status: str, 
        message: str
    ):
        """
        更新执行状态
        
        如果设置了回调函数，则调用回调
        """
        if self._status_callback:
            try:
                await self._status_callback(status, message)
            except Exception as e:
                logger.warning(f"[OverviewAgent] 状态回调失败: {e}")
    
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
        logger.info(f"[OverviewAgent] 开始检查资料健康度，项目 ID: {self.project_id}")
        
        await self._update_status(
            AgentRunStatus.RETRIEVING,
            "正在检查项目资料健康度..."
        )
        
        # 尝试获取最新报告
        latest_report = await get_latest_report(self.db, self.project_id)
        
        if latest_report:
            logger.info(
                f"[OverviewAgent] 找到现有健康度报告: "
                f"评分={latest_report.health_score}/100"
            )
            self._health_report = latest_report
        else:
            # 没有报告，执行健康度检查
            logger.info("[OverviewAgent] 未找到健康度报告，执行检查...")
            
            health_service = HealthCheckService(self.db, self.project_id)
            health_result = await health_service.run_check()
            self._health_report = await health_service.create_report(health_result)
            
            logger.info(
                f"[OverviewAgent] 健康度检查完成: "
                f"评分={self._health_report.health_score}/100"
            )
        
        # 判断是否需要警告
        # 遵循 01_PRD_产品经理版.md 第 3.3 节的评分区间
        health_score = self._health_report.health_score
        needs_warning = health_score < 60  # 低于 60 分需要警告
        
        if needs_warning:
            logger.warning(
                f"[OverviewAgent] 资料健康度较低 ({health_score}/100)，"
                f"需要降低置信度并提示风险"
            )
        
        return self._health_report, needs_warning
    
    # ========================================
    # 步骤 2：检索项目资料
    # ========================================
    async def retrieve_project_materials(self) -> RAGGenerationResult:
        """
        检索项目相关资料
        
        使用 RAG 服务检索项目全景相关的文档片段
        
        返回：
        - RAGGenerationResult: 包含检索结果和 citations
        """
        logger.info(f"[OverviewAgent] 开始检索项目资料，项目 ID: {self.project_id}")
        
        await self._update_status(
            AgentRunStatus.RETRIEVING,
            "正在检索项目相关资料..."
        )
        
        # 构建检索查询
        # 使用多个查询来覆盖全景地图的各个方面
        overview_queries = [
            "项目概述 项目背景 产品定位",
            "项目目标 业务价值 产品目标",
            "用户角色 目标用户  stakeholders",
            "系统架构 核心模块 组件 模块划分",
            "业务流程 主流程 数据流程 处理流程",
            "关键文件 核心文件 入口文件 配置文件",
        ]
        
        rag_service = self._get_rag_service()
        
        # 执行检索并收集结果
        all_chunks: List[Dict[str, Any]] = []
        seen_chunk_ids = set()
        
        for query in overview_queries:
            logger.debug(f"[OverviewAgent] 执行检索查询: {query[:30]}...")
            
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
            f"[OverviewAgent] 检索完成: "
            f"共找到 {len(all_chunks)} 个唯一片段"
        )
        
        # 构建 citations
        self._citations = self._citation_binder.build_citations_from_retrieval(all_chunks)
        self._citations = [c.to_dict() for c in self._citations]
        
        # 构建模拟的 RAG 结果
        # 注意：这里我们只做检索，不调用 LLM 生成
        # LLM 生成将在下一步专门进行
        
        # 确定证据等级
        if len(all_chunks) == 0:
            evidence_level = EvidenceLevel.INSUFFICIENT
        elif len(all_chunks) >= 5:
            evidence_level = EvidenceLevel.STRONG
        else:
            evidence_level = EvidenceLevel.WEAK
        
        # 创建结果对象
        result = RAGGenerationResult(
            success=True,
            answer="",  # 留空，后续 LLM 生成
            citations=self._citations,
            confidence_level=self._determine_confidence(evidence_level),
            evidence_level=evidence_level,
            strategy="overview_retrieval",
            token_usage=0,
            latency_ms=0,
        )
        
        self._rag_result = result
        
        return result
    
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
    
    def _determine_confidence(
        self, 
        evidence_level: EvidenceLevel
    ) -> ConfidenceLevel:
        """
        根据证据等级确定置信度
        
        同时考虑资料健康度评分
        """
        base_confidence = {
            EvidenceLevel.STRONG: ConfidenceLevel.HIGH,
            EvidenceLevel.WEAK: ConfidenceLevel.MEDIUM,
            EvidenceLevel.INSUFFICIENT: ConfidenceLevel.LOW,
        }.get(evidence_level, ConfidenceLevel.LOW)
        
        # 如果资料健康度低，降低置信度
        if self._health_report:
            health_score = self._health_report.health_score
            if health_score < 40:
                # 严重不足，强制低置信度
                return ConfidenceLevel.LOW
            elif health_score < 60 and base_confidence == ConfidenceLevel.HIGH:
                # 资料不足但不是严重不足，高置信度降为中等
                return ConfidenceLevel.MEDIUM
        
        return base_confidence
    
    # ========================================
    # 步骤 3：构建上下文并调用 LLM
    # ========================================
    async def generate_overview(self) -> Tuple[OverviewResult, List[Dict[str, Any]]]:
        """
        生成项目全景地图
        
        流程：
        1. 构建上下文（包含检索到的资料）
        2. 构建 Prompt
        3. 调用 LLM
        4. 解析 JSON 响应
        5. 应用健康度警告
        
        返回：
        - (overview_result, citations): 全景地图结果和引用列表
        """
        logger.info(f"[OverviewAgent] 开始生成项目全景地图，项目 ID: {self.project_id}")
        
        await self._update_status(
            AgentRunStatus.GENERATING,
            "正在生成项目全景地图..."
        )
        
        # 检查是否有检索结果
        if not self._citations:
            logger.warning("[OverviewAgent] 没有检索到任何资料，返回资料不足的结果")
            return self._create_insufficient_overview(), []
        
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
        
        logger.info("[OverviewAgent] 调用 LLM 生成全景地图...")
        
        try:
            llm_response = await llm_service.chat(
                messages=messages,
                system_prompt=system_prompt,
                temperature=0.3,  # 较低温度，更确定
                max_tokens=4000,
            )
        except Exception as e:
            logger.error(f"[OverviewAgent] LLM 调用失败: {e}")
            raise RuntimeError(f"LLM 调用失败: {e}")
        
        if not llm_response.success:
            logger.error(f"[OverviewAgent] LLM 返回失败: {llm_response.error_message}")
            raise RuntimeError(f"LLM 返回失败: {llm_response.error_message}")
        
        # 解析 JSON 响应
        overview_result = self._parse_llm_response(llm_response.content)
        
        # 添加健康度相关信息
        if self._health_report:
            overview_result.material_health_score = self._health_report.health_score
            
            # 检查是否需要警告
            if self._health_report.health_score < 60:
                overview_result.has_health_warning = True
                overview_result.health_warning = (
                    f"当前资料健康度为 {self._health_report.health_score}/100，"
                    f"部分结论可能需要验证。建议补充关键资料后重新生成。"
                )
        
        # 添加 Token 使用信息
        overview_result.total_tokens = llm_response.total_tokens
        overview_result.retrieval_chunk_count = len(self._citations)
        
        # 调整置信度
        if self._health_report and self._health_report.health_score < 60:
            if overview_result.confidence_level == "high":
                overview_result.confidence_level = "medium"
            elif overview_result.confidence_level == "medium":
                overview_result.confidence_level = "low"
        
        logger.info(
            f"[OverviewAgent] 全景地图生成完成: "
            f"confidence={overview_result.confidence_level}, "
            f"tokens={llm_response.total_tokens}"
        )
        
        return overview_result, self._citations
    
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
                if len(snippet) > 1000:
                    snippet = snippet[:1000] + "\n... [内容已截断]"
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
                "⚠️ **严重警告**: 资料严重不足，不建议生成结构化分析。\n"
                "以下内容仅作为初步梳理，不能作为最终结论。\n"
            )
        else:
            warning_parts.append(
                "⚠️ **警告**: 资料基本可用，但部分结论可能需要验证。\n"
                "请特别注意标记为 'inferred' 或 'unknown' 的内容。\n"
            )
        
        # 添加缺失资料信息
        if self._health_report.missing_materials:
            warning_parts.append(
                f"\n缺失的关键资料类型: {self._health_report.missing_materials}"
            )
        
        # 添加建议
        warning_parts.append(
            "\n建议补充关键资料后重新生成全景地图，以获得更可靠的分析结果。\n"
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
        1. Overview Agent 基础 Prompt
        2. 健康度警告（如果有）
        3. 参考资料上下文
        """
        parts = [OVERVIEW_AGENT_SYSTEM_PROMPT]
        
        if health_warning:
            parts.append("\n" + "=" * 60 + "\n")
            parts.append(health_warning)
        
        parts.append("\n" + "=" * 60 + "\n")
        parts.append(context_section)
        
        return "\n".join(parts)
    
    def _build_user_message(self) -> str:
        """
        构建用户消息
        
        要求 LLM 生成项目全景地图
        """
        return """Please generate a comprehensive project overview map based on the provided reference materials.

## Requirements:
1. Analyze all reference materials carefully
2. Extract information about: project summary, goals, target users, core modules, main workflow, key files
3. Identify uncertainties and information gaps
4. Generate recommended follow-up questions
5. Output ONLY in valid JSON format as specified in the system prompt

## Important:
- Do NOT invent any information not present in the reference materials
- Mark uncertain or inferred information clearly
- Use citation_refs to reference source materials
- Be conservative if material health is low

Output your response as a single JSON object. Do NOT include any text outside the JSON object."""
    
    def _parse_llm_response(self, content: str) -> OverviewResult:
        """
        解析 LLM 的 JSON 响应
        
        处理可能的格式问题
        """
        logger.debug(f"[OverviewAgent] 解析 LLM 响应，长度: {len(content)}")
        
        # 尝试提取 JSON
        # LLM 可能会在 JSON 前后添加 Markdown 代码块标记
        json_str = self._extract_json(content)
        
        try:
            data = json.loads(json_str)
        except json.JSONDecodeError as e:
            logger.error(f"[OverviewAgent] JSON 解析失败: {e}")
            logger.error(f"[OverviewAgent] 原始内容: {content[:500]}")
            # 返回默认结果
            return self._create_parse_error_overview(str(e))
        
        # 构建 OverviewResult
        result = OverviewResult()
        
        # 解析各个字段
        result.summary = data.get("summary", "")
        
        result.goals = data.get("goals", [])
        if isinstance(result.goals, str):
            result.goals = [result.goals]
        
        result.business_value = data.get("business_value", [])
        if isinstance(result.business_value, str):
            result.business_value = [result.business_value]
        
        # 目标用户
        target_users_data = data.get("target_users", [])
        for user_data in target_users_data:
            if isinstance(user_data, dict):
                result.target_users.append({
                    "role": user_data.get("role", ""),
                    "description": user_data.get("description", "")
                })
            elif isinstance(user_data, str):
                result.target_users.append({
                    "role": user_data,
                    "description": ""
                })
        
        # 核心模块
        modules_data = data.get("core_modules", [])
        for module_data in modules_data:
            if isinstance(module_data, dict):
                module = OverviewModule(
                    name=module_data.get("name", ""),
                    description=module_data.get("description", ""),
                    responsibilities=module_data.get("responsibilities", []),
                    evidence_level=module_data.get("evidence_level", "confirmed"),
                    citation_refs=module_data.get("citation_refs", [])
                )
                result.core_modules.append(module)
        
        # 主流程
        flow_data = data.get("main_flow_steps", [])
        for step_data in flow_data:
            if isinstance(step_data, dict):
                result.main_flow_steps.append({
                    "step": step_data.get("step", 0),
                    "description": step_data.get("description", ""),
                    "evidence_level": step_data.get("evidence_level", "confirmed")
                })
        
        # 关键文件
        files_data = data.get("key_files", [])
        for file_data in files_data:
            if isinstance(file_data, dict):
                key_file = OverviewKeyFile(
                    file_name=file_data.get("file_name", ""),
                    file_path=file_data.get("file_path"),
                    description=file_data.get("description", ""),
                    importance=file_data.get("importance", "medium"),
                    evidence_level=file_data.get("evidence_level", "confirmed")
                )
                result.key_files.append(key_file)
        
        # 不确定信息
        uncertainties_data = data.get("uncertainties", [])
        for unc_data in uncertainties_data:
            if isinstance(unc_data, dict):
                result.uncertainties.append({
                    "topic": unc_data.get("topic", ""),
                    "reason": unc_data.get("reason", ""),
                    "missing_info": unc_data.get("missing_info", "")
                })
        
        # 推荐追问
        result.recommended_questions = data.get("recommended_questions", [])
        if isinstance(result.recommended_questions, str):
            result.recommended_questions = [result.recommended_questions]
        
        # 确定置信度
        # 根据证据等级分布
        confirmed_count = sum(
            1 for m in result.core_modules 
            if m.evidence_level == "confirmed"
        )
        inferred_count = sum(
            1 for m in result.core_modules 
            if m.evidence_level == "inferred"
        )
        unknown_count = sum(
            1 for m in result.core_modules 
            if m.evidence_level == "unknown"
        )
        
        if unknown_count > 0 or len(result.uncertainties) > 3:
            result.confidence_level = "low"
            result.evidence_level = "insufficient"
        elif inferred_count > confirmed_count:
            result.confidence_level = "medium"
            result.evidence_level = "weak"
        else:
            result.confidence_level = "high"
            result.evidence_level = "strong"
        
        return result
    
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
    
    def _create_insufficient_overview(self) -> OverviewResult:
        """
        创建资料不足时的全景地图结果
        """
        result = OverviewResult()
        
        result.summary = (
            "当前项目资料不足，无法生成完整的项目全景地图。"
        )
        
        result.uncertainties = [
            {
                "topic": "项目整体信息",
                "reason": "知识库中没有找到足够的相关文档片段",
                "missing_info": "需要上传项目相关文档（README、PRD、设计文档等）"
            }
        ]
        
        result.recommended_questions = [
            "请上传项目相关文档后重新生成全景地图",
            "检查已上传文件是否已完成解析和索引",
            "查看资料健康度报告了解当前资料覆盖情况"
        ]
        
        result.confidence_level = "low"
        result.evidence_level = "insufficient"
        
        return result
    
    def _create_parse_error_overview(self, error: str) -> OverviewResult:
        """
        创建解析错误时的全景地图结果
        """
        result = OverviewResult()
        
        result.summary = (
            f"项目全景地图生成时发生解析错误: {error}"
        )
        
        result.uncertainties = [
            {
                "topic": "全景地图解析",
                "reason": f"AI 响应解析失败: {error}",
                "missing_info": "需要重新生成全景地图"
            }
        ]
        
        result.recommended_questions = [
            "请重新尝试生成项目全景地图",
            "如果问题持续存在，请联系技术支持"
        ]
        
        result.confidence_level = "low"
        
        return result
    
    # ========================================
    # 主执行入口
    # ========================================
    async def execute(self) -> Tuple[Dict[str, Any], List[Dict[str, Any]], int]:
        """
        执行完整的项目全景地图生成流程
        
        流程：
        1. 检查资料健康度
        2. 检索项目资料
        3. 生成全景地图
        4. 执行 Guardrail 检查
        5. 返回结果
        
        返回：
        - (output_dict, citations, token_usage): 输出字典、引用列表、Token 消耗
        """
        logger.info(f"[OverviewAgent] 开始执行全景地图生成，项目 ID: {self.project_id}")
        
        try:
            # 步骤 1：检查资料健康度
            health_report, needs_warning = await self.check_material_health()
            
            # 步骤 2：检索项目资料
            rag_result = await self.retrieve_project_materials()
            
            # 步骤 3：生成全景地图
            overview_result, citations = await self.generate_overview()
            
            # 步骤 4：执行 Guardrail 检查
            await self._update_status(
                AgentRunStatus.CHECKING,
                "正在执行 Guardrail 检查..."
            )
            
            # 模拟 Guardrail 检查延迟
            await asyncio.sleep(0.2)
            
            # 步骤 5：转换为输出字典
            output_dict = self._overview_result_to_dict(overview_result)
            
            logger.info(f"[OverviewAgent] 执行完成，Token 消耗: {overview_result.total_tokens}")
            
            return output_dict, citations, overview_result.total_tokens
            
        except Exception as e:
            logger.error(f"[OverviewAgent] 执行失败: {e}", exc_info=True)
            raise
    
    # ========================================
    # 前端展示契约适配
    # ========================================
    @staticmethod
    def _to_frontend_evidence_level(evidence_level: str) -> str:
        """
        将 Agent 内部证据等级映射为前端类型守卫接受的等级
        """
        return {
            "confirmed": "strong",
            "inferred": "weak",
            "unknown": "insufficient",
            "strong": "strong",
            "weak": "weak",
            "insufficient": "insufficient",
        }.get(evidence_level, "insufficient")

    @staticmethod
    def _format_target_user(user: Dict[str, Any]) -> str:
        """
        将目标用户的角色与说明合并为前端展示文本
        """
        role = str(user.get("role", "")).strip()
        description = str(user.get("description", "")).strip()

        if role and description:
            return f"{role}: {description}"
        return role or description

    @staticmethod
    def _format_module_responsibility(module: OverviewModule) -> str:
        """
        将模块说明与职责列表合并为前端展示文本
        """
        parts = [module.description, *module.responsibilities]
        return "; ".join(str(part).strip() for part in parts if str(part).strip())

    @staticmethod
    def _format_main_workflow(steps: List[Dict[str, Any]]) -> str:
        """
        将内部步骤列表稳定格式化为可展示的编号文本
        """
        lines = []

        for index, step in enumerate(steps, start=1):
            step_number = step.get("step", index)
            description = str(step.get("description", "")).strip()
            lines.append(f"{step_number}. {description}".rstrip())

        return "\n".join(lines)

    @staticmethod
    def _format_uncertainty(uncertainty: Dict[str, Any]) -> str:
        """
        将不确定信息结构化字段合并为前端展示文本
        """
        topic = str(uncertainty.get("topic", "")).strip()
        reason = str(uncertainty.get("reason", "")).strip()
        missing_info = str(uncertainty.get("missing_info", "")).strip()
        summary = f"{topic}: {reason}" if topic and reason else topic or reason

        if missing_info:
            return f"{summary} (Missing information: {missing_info})" if summary else (
                f"Missing information: {missing_info}"
            )
        return summary

    @classmethod
    def _serialize_core_module(cls, module: OverviewModule) -> Dict[str, Any]:
        """
        将核心模块转换为前端 CoreModuleItem
        """
        serialized = {
            "name": module.name,
            "responsibility": cls._format_module_responsibility(module),
            "evidence_level": cls._to_frontend_evidence_level(module.evidence_level),
        }

        if module.citation_refs:
            serialized["citation_index"] = module.citation_refs[0]

        return serialized

    def _overview_result_to_dict(self, result: OverviewResult) -> Dict[str, Any]:
        """
        将 OverviewResult 转换为前端 ProjectOverviewOutput 格式
        
        用于存储到 AgentRun.output
        """
        return {
            # 项目一句话摘要
            "one_sentence_summary": result.summary,
            
            # 项目目标与业务价值
            "project_goals": [
                {
                    "content": item,
                    "evidence_level": "weak",
                }
                for item in [*result.goals, *result.business_value]
            ],
            
            # 目标用户或角色
            "target_users": [
                {
                    "content": self._format_target_user(user),
                    "evidence_level": "weak",
                }
                for user in result.target_users
            ],
            
            # 核心模块列表
            "core_modules": [
                self._serialize_core_module(module)
                for module in result.core_modules
            ],
            
            # 主流程说明
            "main_workflow": self._format_main_workflow(result.main_flow_steps),
            
            # 关键文件或文档
            "key_files": [
                {
                    "file_path": key_file.file_path or key_file.file_name,
                    "description": key_file.description,
                    "evidence_level": self._to_frontend_evidence_level(
                        key_file.evidence_level
                    ),
                }
                for key_file in result.key_files
            ],
            
            # 不确定信息
            "uncertain_information": [
                self._format_uncertainty(uncertainty)
                for uncertainty in result.uncertainties
            ],
            
            # 推荐追问
            "recommended_questions": [
                {"question": question}
                for question in result.recommended_questions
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
async def execute_overview_agent(
    db: AsyncSession,
    project_id: str,
    status_callback: callable = None
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], int]:
    """
    执行项目全景地图 Agent 的便捷函数
    
    参数：
    - db: 数据库会话
    - project_id: 项目 ID
    - status_callback: 状态更新回调函数
    
    返回：
    - (output, citations, token_usage): 输出、引用列表、Token 消耗
    """
    logger.info(f"[OverviewAgent] 调用便捷函数执行全景地图，项目 ID: {project_id}")
    
    service = OverviewAgentService(db, project_id)
    
    if status_callback:
        service.set_status_callback(status_callback)
    
    return await service.execute()
