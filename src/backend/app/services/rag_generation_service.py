# ========================================
# Project Insight Copilot v0.2
# RAG 生成服务 - 检索增强生成核心逻辑
# ========================================
# 实现：向量检索、证据判断、Prompt 组装、LLM 调用
# 遵循：02_TDD_开发实现版.md 的 RAG 技术流程
#       03_Agent_Guardrail_AI实现版.md 的 System Prompt 和回答结构
# ========================================
# 改进项：
# - 从配置文件读取 RAG 配置
# - 添加向量库调用的 try-catch
# - 添加日志记录
# - 添加重试机制
# ========================================

import logging
from enum import Enum
from typing import List, Optional, Dict, Any, Tuple
from dataclasses import dataclass, field
import time

from app.config import get_settings
from app.services.embedding import create_embedding_service
from app.services.vector_store import create_vector_store, VectorSearchResult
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
    BindResult,
)
from app.services.guardrail_checker import (
    get_guardrail_checker,
    get_answer_rewriter,
    GuardrailCheckResult,
    DowngradeResult,
    RevisionAction,
)
from app.utils.retry_utils import execute_with_retry_sync


# ========================================
# 日志配置
# ========================================
logger = logging.getLogger(__name__)


# ========================================
# 枚举和数据类定义
# ========================================

class EvidenceLevel(str, Enum):
    """
    证据等级枚举

    根据 03_Agent_Guardrail_AI实现版.md 第 5.3 节：
    - Confirmed Fact: 被引用资料直接支持
    - Reasonable Inference: 基于资料可合理推断，但没有直接证据
    - Unknown: 当前资料不足，不能判断
    """
    STRONG = "strong"
    WEAK = "weak"
    INSUFFICIENT = "insufficient"


class ConfidenceLevel(str, Enum):
    """
    置信度等级枚举
    """
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class RetrievedChunk:
    """
    检索到的文档片段
    
    字段说明：
    - chunk_id: 切片唯一标识符
    - content: 切片完整内容
    - file_name: 文件名
    - file_path: 文件路径
    - section_title: 标题（Markdown 解析时提取）
    - chunk_index: 切片在文件中的序号
    - page_number: 页码（PDF 等文档使用）
    - start_line: 起始行号
    - end_line: 结束行号
    - similarity_score: 相似度分数
    - metadata: 额外元数据
    
    遵循 02_TDD_开发实现版.md 第 4.5.3 节 DocumentChunk 数据模型
    """
    chunk_id: str
    content: str
    file_name: Optional[str] = None
    file_path: Optional[str] = None
    section_title: Optional[str] = None
    chunk_index: Optional[int] = None
    page_number: Optional[int] = None
    start_line: Optional[int] = None
    end_line: Optional[int] = None
    similarity_score: float = 0.0
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class RetrievalResult:
    """
    检索结果
    """
    query: str
    chunks: List[RetrievedChunk]
    total_chunks: int
    sufficient: bool
    evidence_level: EvidenceLevel
    min_similarity: float
    max_similarity: float
    avg_similarity: float
    reason: Optional[str] = None


@dataclass
class RAGGenerationResult:
    """
    RAG 生成结果
    
    扩展字段：
    - guardrail_check_result: Guardrail 检查结果
    - downgrade_result: 置信度降级/重写结果
    - original_answer: 原始回答（在降级/重写前）
    - needs_revision: 是否需要重写（来自 Guardrail 检查）
    """
    success: bool
    answer: str
    citations: List[Dict[str, Any]]
    confidence_level: ConfidenceLevel
    evidence_level: EvidenceLevel
    strategy: str
    token_usage: int
    latency_ms: int
    error_message: str = ""
    is_mock: bool = False
    
    # Guardrail 检查相关字段
    guardrail_check_result: Optional[Dict[str, Any]] = None
    downgrade_result: Optional[Dict[str, Any]] = None
    original_answer: Optional[str] = None
    needs_revision: bool = False
    guardrail_issues: List[str] = field(default_factory=list)


# ========================================
# 全局 System Prompt
# ========================================
# 根据 03_Agent_Guardrail_AI实现版.md 第 5.2 节

GLOBAL_SYSTEM_PROMPT = """You are Project Insight Copilot, an AI assistant for project understanding, handover analysis, and risk discovery.

You must follow these rules strictly:

1. Use only the provided project materials and retrieved context as evidence.
2. Do not invent files, classes, methods, APIs, database tables, business rules, metrics, stakeholders, or implementation details.
3. If the evidence is insufficient, explicitly say: "The current materials do not provide enough evidence to answer this confidently."
4. Separate confirmed facts, reasonable inferences, and unknown information.
5. Every important conclusion should be supported by citations from the retrieved context whenever possible.
6. If no citation supports a conclusion, mark it as an inference or unknown.
7. Do not present assumptions as facts.
8. If the material health score is low, lower the confidence level and warn the user about possible analysis bias.
9. Do not modify, rewrite, or generate production code unless the user explicitly asks for a separate coding task.
10. Prefer being conservative and transparent over being complete but unsupported.
"""

# ========================================
# 回答结构模板
# ========================================
# 根据 03_Agent_Guardrail_AI实现版.md 第 5.4 节

ANSWER_STRUCTURE_TEMPLATE = """## 回答要求

你必须严格按照以下结构生成回答：

## 结论摘要
用 2-4 句话回答用户问题。如果证据不足，明确说明无法提供高置信度回答。

## 已确认信息
列出有资料支持的事实，并附引用来源。格式：
- 事实描述
  引用：[文件名:行号范围]

## 合理推断
列出基于资料可以推断但没有直接证据的内容。如果没有，则写"暂无"。

## 资料不足或不确定点
说明当前无法确认的内容，以及缺少哪些资料。

## 建议追问
给出 3-5 个下一步问题，帮助用户深入了解或补充资料。

## 引用格式说明
- 引用来源必须来自提供的参考资料
- 每个引用必须包含文件名和行号范围（如果有）
- 如果没有直接证据，必须明确标记为"推断"或"资料不足"
"""


# ========================================
# RAG 生成服务类
# ========================================

class RAGGenerationService:
    """
    RAG 生成服务

    实现完整的 RAG 问答流程：
    1. 向量检索获取 TopK 片段
    2. 判断证据是否充足
    3. 组装 RAG Prompt
    4. 调用大模型
    5. 返回结构化回答

    遵循文档规范：
    - 02_TDD_开发实现版.md 第 4.7.2 节 RAG 问答流程
    - 03_Agent_Guardrail_AI实现版.md 第 5 节 Agent Guardrail
    """

    def __init__(
        self,
        top_k: int = None,
        min_similarity_threshold: float = None,
        sufficient_chunk_count: int = None,
        sufficient_avg_similarity: float = None,
    ):
        """
        初始化 RAG 生成服务

        参数：
        - top_k: 检索返回的最大片段数（从配置文件读取，可覆盖）
        - min_similarity_threshold: 最小相似度阈值（从配置文件读取，可覆盖）
        - sufficient_chunk_count: 认为证据充足的最小片段数（从配置文件读取，可覆盖）
        - sufficient_avg_similarity: 认为证据充足的平均相似度（从配置文件读取，可覆盖）
        """
        # 从配置文件读取默认值
        settings = get_settings()

        self.top_k = top_k if top_k is not None else settings.RAG_TOP_K
        self.min_similarity_threshold = (
            min_similarity_threshold
            if min_similarity_threshold is not None
            else settings.RAG_MIN_SIMILARITY_THRESHOLD
        )
        self.sufficient_chunk_count = (
            sufficient_chunk_count
            if sufficient_chunk_count is not None
            else settings.RAG_SUFFICIENT_CHUNK_COUNT
        )
        self.sufficient_avg_similarity = (
            sufficient_avg_similarity
            if sufficient_avg_similarity is not None
            else settings.RAG_SUFFICIENT_AVG_SIMILARITY
        )

        self._embedding_service = None
        self._vector_store = None
        self._llm_service = None

        logger.info(
            f"RAG 生成服务初始化完成: "
            f"top_k={self.top_k}, "
            f"min_similarity={self.min_similarity_threshold}, "
            f"sufficient_chunks={self.sufficient_chunk_count}, "
            f"sufficient_avg_similarity={self.sufficient_avg_similarity}"
        )

    def _get_embedding_service(self):
        if self._embedding_service is None:
            self._embedding_service = create_embedding_service()
        return self._embedding_service

    def _get_vector_store(self):
        if self._vector_store is None:
            self._vector_store = create_vector_store()
        return self._vector_store

    def _get_llm_service(self) -> BaseLLMService:
        if self._llm_service is None:
            self._llm_service = create_llm_service()
        return self._llm_service

    # ========================================
    # 步骤 1：向量检索
    # ========================================

    def retrieve(
        self,
        query: str,
        project_id: str,
        top_k: int = None,
        min_similarity_threshold: float = None,
    ) -> RetrievalResult:
        """
        执行向量检索

        流程：
        1. 将查询文本向量化
        2. 在向量库中检索相似片段（带重试机制）
        3. 应用相似度阈值过滤
        4. 判断证据是否充足

        参数：
        - query: 用户问题
        - project_id: 项目 ID
        - top_k: 可选，覆盖默认的 top_k
        - min_similarity_threshold: 可选，覆盖默认的相似度阈值

        返回：
        - RetrievalResult: 包含检索结果和证据判断
        """
        actual_top_k = top_k or self.top_k
        actual_threshold = min_similarity_threshold or self.min_similarity_threshold

        logger.info(f"开始向量检索: query='{query[:50]}...', project_id={project_id}, top_k={actual_top_k}")

        # 1. 生成查询向量
        embedding_service = self._get_embedding_service()

        try:
            embed_result = execute_with_retry_sync(
                embedding_service.embed_query_sync,
                query,
                retry_exceptions=(Exception,),
            )
        except Exception as e:
            logger.error(f"查询向量化失败（重试后）: {e}")
            return RetrievalResult(
                query=query,
                chunks=[],
                total_chunks=0,
                sufficient=False,
                evidence_level=EvidenceLevel.INSUFFICIENT,
                min_similarity=0.0,
                max_similarity=0.0,
                avg_similarity=0.0,
                reason=f"查询向量化失败: {e}"
            )

        if not embed_result.success or not embed_result.embeddings:
            logger.warning(f"查询向量化返回失败: {embed_result.error_message}")
            return RetrievalResult(
                query=query,
                chunks=[],
                total_chunks=0,
                sufficient=False,
                evidence_level=EvidenceLevel.INSUFFICIENT,
                min_similarity=0.0,
                max_similarity=0.0,
                avg_similarity=0.0,
                reason=f"查询向量化失败: {embed_result.error_message}"
            )

        query_embedding = embed_result.embeddings[0]
        logger.debug(f"查询向量化成功，向量维度: {len(query_embedding)}")

        # 2. 向量检索（带 try-catch 和重试）
        vector_store = self._get_vector_store()

        try:
            search_results = execute_with_retry_sync(
                vector_store.search,
                query_embedding=query_embedding,
                n_results=actual_top_k,
                project_id=project_id,
                retry_exceptions=(Exception,),
            )
            logger.info(f"向量检索完成，初始找到 {len(search_results)} 个片段")
        except Exception as e:
            logger.error(f"向量库检索失败（重试后）: {e}")
            return RetrievalResult(
                query=query,
                chunks=[],
                total_chunks=0,
                sufficient=False,
                evidence_level=EvidenceLevel.INSUFFICIENT,
                min_similarity=0.0,
                max_similarity=0.0,
                avg_similarity=0.0,
                reason=f"向量库检索失败: {e}"
            )

        # 3. 应用阈值过滤并转换格式
        filtered_chunks: List[RetrievedChunk] = []
        scores: List[float] = []

        for r in search_results:
            if r.score >= actual_threshold:
                chunk = self._convert_to_retrieved_chunk(r)
                filtered_chunks.append(chunk)
                scores.append(r.score)
                logger.debug(
                    f"片段通过阈值过滤: file={chunk.file_name}, "
                    f"similarity={r.score:.4f}"
                )

        # 4. 计算统计信息
        total_chunks = len(filtered_chunks)
        min_similarity = min(scores) if scores else 0.0
        max_similarity = max(scores) if scores else 0.0
        avg_similarity = sum(scores) / len(scores) if scores else 0.0

        # 5. 判断证据是否充足
        sufficient, evidence_level, reason = self._judge_evidence_sufficiency(
            chunk_count=total_chunks,
            avg_similarity=avg_similarity,
            max_similarity=max_similarity
        )

        logger.info(
            f"检索结果: 过滤后 {total_chunks} 个片段, "
            f"证据等级={evidence_level.value}, "
            f"充足={sufficient}, "
            f"平均相似度={avg_similarity:.4f}"
        )

        return RetrievalResult(
            query=query,
            chunks=filtered_chunks,
            total_chunks=total_chunks,
            sufficient=sufficient,
            evidence_level=evidence_level,
            min_similarity=min_similarity,
            max_similarity=max_similarity,
            avg_similarity=avg_similarity,
            reason=reason
        )

    def _convert_to_retrieved_chunk(self, result: VectorSearchResult) -> RetrievedChunk:
        """
        将 VectorSearchResult 转换为 RetrievedChunk
        
        从 metadata 中提取所有必要字段：
        - section_title: 标题（Markdown 解析时提取）
        - chunk_index: 切片在文件中的序号
        - page_number: 页码（PDF 等文档使用）
        - file_id: 所属文件 ID
        - vector_id: 向量库中的 ID
        
        遵循 02_TDD_开发实现版.md 第 4.5.3 节 DocumentChunk 数据模型
        """
        metadata = result.metadata or {}

        return RetrievedChunk(
            chunk_id=result.id,
            content=result.content,
            file_name=metadata.get("file_name"),
            file_path=metadata.get("file_path"),
            section_title=metadata.get("section_title"),
            chunk_index=metadata.get("chunk_index"),
            page_number=metadata.get("page_number"),
            start_line=metadata.get("start_line"),
            end_line=metadata.get("end_line"),
            similarity_score=result.score,
            metadata=metadata
        )

    # ========================================
    # 步骤 2：证据充足性判断
    # ========================================

    def _judge_evidence_sufficiency(
        self,
        chunk_count: int,
        avg_similarity: float,
        max_similarity: float,
    ) -> Tuple[bool, EvidenceLevel, str]:
        """
        判断检索到的证据是否充足

        判断规则：
        1. 强证据（STRONG）：
           - 片段数 >= sufficient_chunk_count
           - 平均相似度 >= sufficient_avg_similarity

        2. 弱证据（WEAK）：
           - 有一些相关片段，但数量或相似度不足

        3. 证据不足（INSUFFICIENT）：
           - 没有相关片段或相关性极低

        返回：
        - (是否充足, 证据等级, 原因说明)
        """
        if chunk_count == 0:
            return False, EvidenceLevel.INSUFFICIENT, "未找到相关文档片段"

        if chunk_count >= self.sufficient_chunk_count and avg_similarity >= self.sufficient_avg_similarity:
            return True, EvidenceLevel.STRONG, f"找到 {chunk_count} 个相关片段，平均相似度 {avg_similarity:.2f}"

        if max_similarity >= self.min_similarity_threshold:
            return False, EvidenceLevel.WEAK, f"找到 {chunk_count} 个片段，但数量或相似度不足（平均 {avg_similarity:.2f}）"

        return False, EvidenceLevel.INSUFFICIENT, f"片段相关性过低（最高 {max_similarity:.2f} < 阈值 {self.min_similarity_threshold}）"

    # ========================================
    # 步骤 3：组装 RAG Prompt
    # ========================================

    def build_rag_prompt(
        self,
        query: str,
        retrieval_result: RetrievalResult,
        conversation_history: Optional[List[Dict[str, Any]]] = None,
    ) -> Tuple[str, List[LLMMessage]]:
        """
        组装 RAG Prompt

        包含：
        1. 全局 System Prompt
        2. 回答结构要求
        3. 检索到的参考资料
        4. 用户问题

        参数：
        - query: 用户问题
        - retrieval_result: 检索结果
        - conversation_history: 对话历史（可选）

        返回：
        - (system_prompt, messages): 系统提示和消息列表
        """
        logger.debug("开始组装 RAG Prompt")

        # 构建参考资料部分
        context_section = self._build_context_section(retrieval_result)

        # 构建完整的系统提示
        system_prompt = f"""{GLOBAL_SYSTEM_PROMPT}

{ANSWER_STRUCTURE_TEMPLATE}

## 当前证据状态
- 证据等级：{retrieval_result.evidence_level.value}
- 检索到片段数：{retrieval_result.total_chunks}
- 证据充足：{'是' if retrieval_result.sufficient else '否'}
- 原因：{retrieval_result.reason or '无'}

## 参考资料
{context_section}

## 重要提示
- 如果证据等级为 insufficient，请在回答中明确说明资料不足
- 所有结论必须基于提供的参考资料
- 不要编造任何未在参考资料中出现的信息
"""

        # 构建消息列表
        messages: List[LLMMessage] = []

        # 添加对话历史（如果有）
        if conversation_history:
            for msg in conversation_history[-5:]:
                role = msg.get("role", "user")
                content = msg.get("content", "")
                if role in ["user", "assistant"]:
                    messages.append(LLMMessage(role=role, content=content))
            logger.debug(f"添加了 {len(messages)} 条历史消息到上下文")

        # 添加当前用户问题
        user_content = f"""{query}

请基于提供的参考资料回答，并严格按照要求的结构输出。"""

        messages.append(LLMMessage(role="user", content=user_content))
        logger.debug(f"RAG Prompt 组装完成，消息数: {len(messages)}")

        return system_prompt, messages

    def _build_context_section(self, retrieval_result: RetrievalResult) -> str:
        """
        构建参考资料部分
        """
        if not retrieval_result.chunks:
            return """[没有找到相关参考资料]

重要说明：
- 当前知识库中没有找到与问题相关的文档片段
- 请不要编造任何信息
- 明确说明资料不足，无法提供高置信度回答
"""

        lines = []
        for i, chunk in enumerate(retrieval_result.chunks, 1):
            # 构建引用标识
            ref_parts = [f"[{i}]"]
            if chunk.file_name:
                ref_parts.append(f"文件: {chunk.file_name}")
            if chunk.start_line is not None and chunk.end_line is not None:
                ref_parts.append(f"行: {chunk.start_line}-{chunk.end_line}")
            ref_parts.append(f"相似度: {chunk.similarity_score:.2f}")

            ref_line = " ".join(ref_parts)
            lines.append(ref_line)

            # 添加内容（截断过长内容）
            content_preview = chunk.content
            if len(content_preview) > 1500:
                content_preview = content_preview[:1500] + "\n... [内容已截断]"

            lines.append(f"内容:\n{content_preview}")
            lines.append("-" * 60)

        return "\n".join(lines)

    # ========================================
    # 步骤 4：调用大模型生成回答
    # ========================================

    async def generate_async(
        self,
        query: str,
        project_id: str,
        conversation_history: Optional[List[Dict[str, Any]]] = None,
        temperature: float = 0.3,
        max_tokens: int = 3000,
        material_health_score: Optional[int] = None,
    ) -> RAGGenerationResult:
        """
        异步执行完整 RAG 流程

        流程：
        1. 执行向量检索
        2. 组装 RAG Prompt
        3. 调用 LLM 生成回答
        4. 构建返回结果

        参数：
        - query: 用户问题
        - project_id: 项目 ID
        - conversation_history: 对话历史
        - temperature: 温度参数（RAG 问答建议较低，如 0.3）
        - max_tokens: 最大生成 token 数
        - material_health_score: 项目资料健康度评分（0-100），用于 Guardrail 检查

        返回：
        - RAGGenerationResult: 包含回答、引用、置信度等
        """
        start_time = time.time()
        logger.info(f"开始 RAG 生成: query='{query[:50]}...', project_id={project_id}")

        try:
            # 1. 执行检索
            retrieval_result = self.retrieve(query, project_id)

            # 2. 组装 Prompt
            system_prompt, messages = self.build_rag_prompt(
                query=query,
                retrieval_result=retrieval_result,
                conversation_history=conversation_history
            )

            # 3. 调用 LLM
            llm_service = self._get_llm_service()

            logger.debug(f"调用 LLM: model={self._llm_service.__class__.__name__}, temperature={temperature}")

            try:
                llm_response = await llm_service.chat(
                    messages=messages,
                    system_prompt=system_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
            except Exception as e:
                logger.error(f"LLM 调用失败: {e}")
                return RAGGenerationResult(
                    success=False,
                    answer="",
                    citations=[],
                    confidence_level=ConfidenceLevel.LOW,
                    evidence_level=EvidenceLevel.INSUFFICIENT,
                    strategy="rag",
                    token_usage=0,
                    latency_ms=int((time.time() - start_time) * 1000),
                    error_message=f"LLM 调用失败: {e}"
                )

            if not llm_response.success:
                logger.warning(f"LLM 返回失败: {llm_response.error_message}")
                return RAGGenerationResult(
                    success=False,
                    answer="",
                    citations=[],
                    confidence_level=ConfidenceLevel.LOW,
                    evidence_level=EvidenceLevel.INSUFFICIENT,
                    strategy="rag",
                    token_usage=0,
                    latency_ms=int((time.time() - start_time) * 1000),
                    error_message=f"LLM 调用失败: {llm_response.error_message}",
                    is_mock=llm_response.is_mock
                )

            # 4. 构建引用列表
            citations = self._build_citations(retrieval_result)

            # 5. 确定初始置信度和证据等级
            initial_confidence_level = self._determine_confidence_level(
                retrieval_result=retrieval_result,
                is_mock=llm_response.is_mock
            )

            # ========================================
            # 6. 执行 Guardrail 检查（新增）
            # ========================================
            # 将 citation 字典转换为 Citation 对象
            citation_objects = [Citation.from_dict(c) for c in citations]
            
            # 执行 Guardrail 检查
            guardrail_checker = get_guardrail_checker()
            answer_rewriter = get_answer_rewriter()
            
            # 使用传入的 material_health_score（如果为 None，由 checker 保守处理）
            # 该分数来自 MaterialHealthReport，由 health_check_service.get_latest_report() 获取
            
            # 执行检查和处理
            check_result, downgrade_result = answer_rewriter.process_answer(
                answer_content=llm_response.content,
                citations=citation_objects,
                material_health_score=material_health_score,
                original_confidence=initial_confidence_level.value,
            )
            
            # 记录检查结果
            logger.info(
                f"Guardrail 检查完成: "
                f"has_unsupported_claims={check_result.has_unsupported_claims}, "
                f"missing_citations={len(check_result.missing_citations)}, "
                f"needs_revision={check_result.needs_revision}, "
                f"action={downgrade_result.action.value}"
            )

            # 7. 应用降级/重写结果
            final_answer = downgrade_result.modified_answer
            original_answer = llm_response.content
            
            # 根据 Guardrail 结果调整置信度
            final_confidence_level = initial_confidence_level
            if downgrade_result.confidence_downgraded:
                if initial_confidence_level == ConfidenceLevel.HIGH:
                    final_confidence_level = ConfidenceLevel.MEDIUM
                elif initial_confidence_level == ConfidenceLevel.MEDIUM:
                    final_confidence_level = ConfidenceLevel.LOW
            
            # 8. 准备 Guardrail 相关元数据
            guardrail_check_dict = check_result.to_full_dict()
            downgrade_dict = {
                "action": downgrade_result.action.value,
                "warning_added": downgrade_result.warning_added,
                "confidence_downgraded": downgrade_result.confidence_downgraded,
                "unknown_declared": downgrade_result.unknown_declared,
            }

            latency_ms = int((time.time() - start_time) * 1000)

            logger.info(
                f"RAG 生成完成: "
                f"成功={llm_response.success}, "
                f"初始置信度={initial_confidence_level.value}, "
                f"最终置信度={final_confidence_level.value}, "
                f"证据等级={retrieval_result.evidence_level.value}, "
                f"Token={llm_response.total_tokens}, "
                f"耗时={latency_ms}ms, "
                f"Guardrail检查={check_result.needs_revision}"
            )

            return RAGGenerationResult(
                success=True,
                answer=final_answer,
                citations=citations,
                confidence_level=final_confidence_level,
                evidence_level=retrieval_result.evidence_level,
                strategy="rag",
                token_usage=llm_response.total_tokens,
                latency_ms=latency_ms,
                is_mock=llm_response.is_mock,
                # Guardrail 相关字段
                guardrail_check_result=guardrail_check_dict,
                downgrade_result=downgrade_dict,
                original_answer=original_answer,
                needs_revision=check_result.needs_revision,
                guardrail_issues=check_result.issues_summary,
            )

        except Exception as e:
            logger.error(f"RAG 生成异常: {e}", exc_info=True)
            return RAGGenerationResult(
                success=False,
                answer="",
                citations=[],
                confidence_level=ConfidenceLevel.LOW,
                evidence_level=EvidenceLevel.INSUFFICIENT,
                strategy="rag",
                token_usage=0,
                latency_ms=int((time.time() - start_time) * 1000),
                error_message=f"RAG 生成失败: {str(e)}"
            )

    def generate_sync(
        self,
        query: str,
        project_id: str,
        conversation_history: Optional[List[Dict[str, Any]]] = None,
        temperature: float = 0.3,
        max_tokens: int = 3000,
    ) -> RAGGenerationResult:
        """
        同步执行完整 RAG 流程
        用于 BackgroundTasks
        """
        start_time = time.time()
        logger.info(f"开始同步 RAG 生成: query='{query[:50]}...', project_id={project_id}")

        try:
            # 1. 执行检索
            retrieval_result = self.retrieve(query, project_id)

            # 2. 组装 Prompt
            system_prompt, messages = self.build_rag_prompt(
                query=query,
                retrieval_result=retrieval_result,
                conversation_history=conversation_history
            )

            # 3. 调用 LLM
            llm_service = self._get_llm_service()

            try:
                llm_response = llm_service.chat_sync(
                    messages=messages,
                    system_prompt=system_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
            except Exception as e:
                logger.error(f"LLM 同步调用失败: {e}")
                return RAGGenerationResult(
                    success=False,
                    answer="",
                    citations=[],
                    confidence_level=ConfidenceLevel.LOW,
                    evidence_level=EvidenceLevel.INSUFFICIENT,
                    strategy="rag",
                    token_usage=0,
                    latency_ms=int((time.time() - start_time) * 1000),
                    error_message=f"LLM 调用失败: {e}"
                )

            if not llm_response.success:
                return RAGGenerationResult(
                    success=False,
                    answer="",
                    citations=[],
                    confidence_level=ConfidenceLevel.LOW,
                    evidence_level=EvidenceLevel.INSUFFICIENT,
                    strategy="rag",
                    token_usage=0,
                    latency_ms=int((time.time() - start_time) * 1000),
                    error_message=f"LLM 调用失败: {llm_response.error_message}",
                    is_mock=llm_response.is_mock
                )

            # 4. 构建引用列表
            citations = self._build_citations(retrieval_result)

            # 5. 确定初始置信度
            initial_confidence_level = self._determine_confidence_level(
                retrieval_result=retrieval_result,
                is_mock=llm_response.is_mock
            )

            # ========================================
            # 6. 执行 Guardrail 检查（新增）
            # ========================================
            # 将 citation 字典转换为 Citation 对象
            citation_objects = [Citation.from_dict(c) for c in citations]
            
            # 执行 Guardrail 检查
            guardrail_checker = get_guardrail_checker()
            answer_rewriter = get_answer_rewriter()
            
            # TODO: 未来可以从项目上下文获取 material_health_score
            material_health_score = None
            
            # 执行检查和处理
            check_result, downgrade_result = answer_rewriter.process_answer(
                answer_content=llm_response.content,
                citations=citation_objects,
                material_health_score=material_health_score,
                original_confidence=initial_confidence_level.value,
            )
            
            # 记录检查结果
            logger.info(
                f"Guardrail 检查完成(同步): "
                f"has_unsupported_claims={check_result.has_unsupported_claims}, "
                f"needs_revision={check_result.needs_revision}"
            )

            # 7. 应用降级/重写结果
            final_answer = downgrade_result.modified_answer
            original_answer = llm_response.content
            
            # 根据 Guardrail 结果调整置信度
            final_confidence_level = initial_confidence_level
            if downgrade_result.confidence_downgraded:
                if initial_confidence_level == ConfidenceLevel.HIGH:
                    final_confidence_level = ConfidenceLevel.MEDIUM
                elif initial_confidence_level == ConfidenceLevel.MEDIUM:
                    final_confidence_level = ConfidenceLevel.LOW
            
            # 8. 准备 Guardrail 相关元数据
            guardrail_check_dict = check_result.to_full_dict()
            downgrade_dict = {
                "action": downgrade_result.action.value,
                "warning_added": downgrade_result.warning_added,
                "confidence_downgraded": downgrade_result.confidence_downgraded,
                "unknown_declared": downgrade_result.unknown_declared,
            }

            latency_ms = int((time.time() - start_time) * 1000)

            logger.info(
                f"同步 RAG 生成完成: "
                f"成功={llm_response.success}, "
                f"初始置信度={initial_confidence_level.value}, "
                f"最终置信度={final_confidence_level.value}, "
                f"Token={llm_response.total_tokens}, "
                f"耗时={latency_ms}ms, "
                f"Guardrail检查={check_result.needs_revision}"
            )

            return RAGGenerationResult(
                success=True,
                answer=final_answer,
                citations=citations,
                confidence_level=final_confidence_level,
                evidence_level=retrieval_result.evidence_level,
                strategy="rag",
                token_usage=llm_response.total_tokens,
                latency_ms=latency_ms,
                is_mock=llm_response.is_mock,
                # Guardrail 相关字段
                guardrail_check_result=guardrail_check_dict,
                downgrade_result=downgrade_dict,
                original_answer=original_answer,
                needs_revision=check_result.needs_revision,
                guardrail_issues=check_result.issues_summary,
            )

        except Exception as e:
            logger.error(f"同步 RAG 生成异常: {e}", exc_info=True)
            return RAGGenerationResult(
                success=False,
                answer="",
                citations=[],
                confidence_level=ConfidenceLevel.LOW,
                evidence_level=EvidenceLevel.INSUFFICIENT,
                strategy="rag",
                token_usage=0,
                latency_ms=int((time.time() - start_time) * 1000),
                error_message=f"RAG 生成失败: {str(e)}"
            )

    def _build_citations(self, retrieval_result: RetrievalResult) -> List[Dict[str, Any]]:
        """
        构建引用列表，用于保存到数据库
        
        使用 Citation Binder 服务构建完整的 Citation 结构，
        包含用户要求的所有字段：
        - file_name: 文件名
        - file_path: 文件路径
        - section_title: 标题
        - chunk_index: 切片序号
        - page_number: 页码
        - start_line: 起始行号
        - end_line: 结束行号
        - snippet: 内容摘要
        - similarity_score: 相似度分数
        
        遵循原则：
        - Confirmed Fact 尽量绑定 citation
        - 没有 citation 的内容必须标记为推断或未知
        - 不伪造 citation
        - 不把 citation 简化成只有文件名
        """
        # 获取 Citation Binder 服务
        citation_binder = get_citation_binder()
        
        # 将检索片段转换为 chunk_data 列表
        chunk_data_list = []
        for chunk in retrieval_result.chunks:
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
            chunk_data_list.append(chunk_data)
        
        # 使用 Citation Binder 构建 Citation 对象
        citations = citation_binder.build_citations_from_retrieval(chunk_data_list)
        
        # 验证 citations（日志记录问题，不阻断流程）
        all_valid, issues = citation_binder.validate_citations(citations)
        if not all_valid:
            logger.warning(f"Citation 验证发现问题: {issues}")
        
        # 转换为字典格式
        return [c.to_dict() for c in citations]
    
    def bind_citations_to_answer(
        self,
        answer_content: str,
        citations: List[Dict[str, Any]],
        similarity_threshold: float = None
    ) -> Dict[str, Any]:
        """
        将引用绑定到 AI 回答
        
        执行绑定逻辑：
        1. 过滤相似度低于阈值的引用
        2. 按证据状态分组
        3. 统计各类引用数量
        
        参数：
        - answer_content: AI 回答内容
        - citations: Citation 字典列表
        - similarity_threshold: 相似度阈值（默认使用配置中的 RAG_MIN_SIMILARITY_THRESHOLD）
        
        返回：
        - BindResult 字典格式
        """
        if similarity_threshold is None:
            similarity_threshold = self.min_similarity_threshold
        
        # 获取 Citation Binder 服务
        citation_binder = get_citation_binder()
        
        # 将字典转换为 Citation 对象
        citation_objects = [Citation.from_dict(c) for c in citations]
        
        # 执行绑定
        bind_result = citation_binder.bind_citations_to_answer(
            answer_content=answer_content,
            citations=citation_objects,
            similarity_threshold=similarity_threshold
        )
        
        logger.info(
            f"引用绑定完成: "
            f"total={bind_result.total_citations}, "
            f"confirmed={bind_result.confirmed_count}, "
            f"inferred={bind_result.inferred_count}, "
            f"unknown={bind_result.unknown_count}"
        )
        
        return bind_result.to_dict()
    
    def create_unknown_citation(self, reason: str = "资料不足") -> Dict[str, Any]:
        """
        创建一个表示"资料不足"的占位 Citation
        
        用于：
        - 没有找到任何相关引用时
        - 需要明确标记某些内容为未知时
        
        注意：这不是伪造引用，而是明确标记为 Unknown
        """
        citation_binder = get_citation_binder()
        citation = citation_binder.create_unknown_placeholder(reason)
        return citation.to_dict()

    def _determine_confidence_level(
        self,
        retrieval_result: RetrievalResult,
        is_mock: bool,
    ) -> ConfidenceLevel:
        """
        根据检索结果和证据等级确定置信度
        """
        if is_mock:
            return ConfidenceLevel.LOW

        if retrieval_result.evidence_level == EvidenceLevel.STRONG:
            return ConfidenceLevel.HIGH
        elif retrieval_result.evidence_level == EvidenceLevel.WEAK:
            return ConfidenceLevel.MEDIUM
        else:
            return ConfidenceLevel.LOW


# ========================================
# 便捷函数
# ========================================

_rag_service_instance: Optional[RAGGenerationService] = None


def get_rag_service() -> RAGGenerationService:
    """
    获取 RAG 生成服务单例
    """
    global _rag_service_instance
    if _rag_service_instance is None:
        _rag_service_instance = RAGGenerationService()
    return _rag_service_instance


def reset_rag_service():
    """
    重置 RAG 服务实例（用于测试）
    """
    global _rag_service_instance
    _rag_service_instance = None
