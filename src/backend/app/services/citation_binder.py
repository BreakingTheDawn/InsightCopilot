# ========================================
# Project Insight Copilot v0.2
# Citation Binder 引用绑定服务
# ========================================
# 职责：
# 1. 定义 Citation 数据结构
# 2. 绑定检索片段到 AI 回答中的已确认事实
# 3. 区分 Confirmed Fact、Reasonable Inference、Unknown
# 4. 确保不伪造引用，不简化引用
# ========================================
# 遵循文档：
# - 02_TDD_开发实现版.md 第 4.7 节 RAG 流程
# - 03_Agent_Guardrail_AI实现版.md 第 5.3 节 证据等级
# ========================================

import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum


# ========================================
# 日志配置
# ========================================
logger = logging.getLogger(__name__)


# ========================================
# 枚举定义
# ========================================

class EvidenceStatus(str, Enum):
    """
    证据状态枚举
    
    根据 03_Agent_Guardrail_AI实现版.md 第 5.3 节：
    - CONFIRMED_FACT: 被引用资料直接支持
    - REASONABLE_INFERENCE: 基于资料可合理推断，但没有直接证据
    - UNKNOWN: 当前资料不足，不能判断
    """
    CONFIRMED_FACT = "confirmed_fact"
    REASONABLE_INFERENCE = "reasonable_inference"
    UNKNOWN = "unknown"


# ========================================
# 数据类定义
# ========================================

@dataclass
class Citation:
    """
    Citation 引用数据结构
    
    根据用户要求，必须包含以下字段：
    - file_name: 文件名
    - file_path: 文件路径
    - section_title: 标题（Markdown 解析时提取）
    - chunk_index: 切片在文件中的序号
    - page_number: 页码（PDF 等文档使用）
    - start_line: 起始行号
    - end_line: 结束行号
    - snippet: 内容摘要（用于展示）
    - similarity_score: 相似度分数
    
    额外字段（用于内部处理）：
    - chunk_id: 切片唯一标识符
    - vector_id: 向量库中的 ID
    - file_id: 所属文件 ID
    - evidence_status: 证据状态
    """
    # 必填字段（用户要求）
    file_name: Optional[str] = None
    file_path: Optional[str] = None
    section_title: Optional[str] = None
    chunk_index: Optional[int] = None
    page_number: Optional[int] = None
    start_line: Optional[int] = None
    end_line: Optional[int] = None
    snippet: Optional[str] = None
    similarity_score: float = 0.0
    
    # 内部字段
    chunk_id: Optional[str] = None
    vector_id: Optional[str] = None
    file_id: Optional[str] = None
    evidence_status: EvidenceStatus = EvidenceStatus.CONFIRMED_FACT
    
    # 额外元数据
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典格式，用于存储到 ChatMessage.citations
        
        注意：只包含用户要求的字段和必要的内部字段
        """
        result = {
            # 必填字段（用户要求）
            "file_name": self.file_name,
            "file_path": self.file_path,
            "section_title": self.section_title,
            "chunk_index": self.chunk_index,
            "page_number": self.page_number,
            "start_line": self.start_line,
            "end_line": self.end_line,
            "snippet": self.snippet,
            "similarity_score": self.similarity_score,
            
            # 内部字段
            "chunk_id": self.chunk_id,
            "vector_id": self.vector_id,
            "file_id": self.file_id,
            "evidence_status": self.evidence_status.value,
            
            # 额外元数据
            "metadata": self.metadata,
        }
        return result
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Citation":
        """
        从字典恢复 Citation 对象
        """
        evidence_status = EvidenceStatus.CONFIRMED_FACT
        if "evidence_status" in data:
            try:
                evidence_status = EvidenceStatus(data["evidence_status"])
            except ValueError:
                pass
        
        return cls(
            file_name=data.get("file_name"),
            file_path=data.get("file_path"),
            section_title=data.get("section_title"),
            chunk_index=data.get("chunk_index"),
            page_number=data.get("page_number"),
            start_line=data.get("start_line"),
            end_line=data.get("end_line"),
            snippet=data.get("snippet"),
            similarity_score=data.get("similarity_score", 0.0),
            chunk_id=data.get("chunk_id"),
            vector_id=data.get("vector_id"),
            file_id=data.get("file_id"),
            evidence_status=evidence_status,
            metadata=data.get("metadata", {}),
        )
    
    def get_display_reference(self) -> str:
        """
        获取用于前端展示的引用字符串
        
        格式示例：
        - "README.md:10-30"
        - "docs/architecture.md [架构设计]:5-20"
        - "report.pdf 第 3 页"
        """
        parts = []
        
        if self.file_name:
            parts.append(self.file_name)
        
        if self.section_title:
            parts.append(f"[{self.section_title}]")
        
        if self.page_number is not None:
            parts.append(f"第 {self.page_number} 页")
        elif self.start_line is not None and self.end_line is not None:
            parts.append(f":{self.start_line}-{self.end_line}")
        elif self.start_line is not None:
            parts.append(f":{self.start_line}")
        
        if not parts:
            return "未知来源"
        
        return " ".join(parts)


@dataclass
class BindResult:
    """
    引用绑定结果
    """
    success: bool
    
    # 绑定的引用列表
    citations: List[Citation] = field(default_factory=list)
    
    # 按证据状态分组
    confirmed_citations: List[Citation] = field(default_factory=list)
    inferred_citations: List[Citation] = field(default_factory=list)
    unknown_citations: List[Citation] = field(default_factory=list)
    
    # 统计信息
    total_citations: int = 0
    confirmed_count: int = 0
    inferred_count: int = 0
    unknown_count: int = 0
    
    # 错误信息
    error_message: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典格式
        """
        return {
            "success": self.success,
            "citations": [c.to_dict() for c in self.citations],
            "confirmed_citations": [c.to_dict() for c in self.confirmed_citations],
            "inferred_citations": [c.to_dict() for c in self.inferred_citations],
            "unknown_citations": [c.to_dict() for c in self.unknown_citations],
            "total_citations": self.total_citations,
            "confirmed_count": self.confirmed_count,
            "inferred_count": self.inferred_count,
            "unknown_count": self.unknown_count,
            "error_message": self.error_message,
        }


# ========================================
# Citation Binder 服务类
# ========================================

class CitationBinder:
    """
    引用绑定服务
    
    核心职责：
    1. 从检索结果构建 Citation 对象
    2. 将 AI 回答中的内容与引用绑定
    3. 区分 Confirmed Fact、Reasonable Inference、Unknown
    4. 确保不伪造引用，不简化引用
    
    遵循原则：
    - Confirmed Fact 尽量绑定 citation
    - 没有 citation 的内容必须标记为推断或未知
    - 不伪造 citation
    - 不把检索不到的内容写成已确认事实
    - 不把 citation 简化成只有文件名
    """
    
    # 内容摘要长度
    SNIPPET_MAX_LENGTH = 300
    
    # 最小相似度阈值（低于此值的片段不标记为 Confirmed Fact）
    MIN_CONFIRMED_SIMILARITY = 0.6
    
    def __init__(self):
        logger.info("Citation Binder 服务初始化完成")
    
    def build_citation_from_chunk(
        self,
        chunk_data: Dict[str, Any],
        evidence_status: EvidenceStatus = EvidenceStatus.CONFIRMED_FACT
    ) -> Citation:
        """
        从检索片段数据构建 Citation 对象
        
        参数：
        - chunk_data: 检索片段数据，包含：
          - chunk_id: 切片 ID
          - content: 切片内容
          - file_name: 文件名
          - file_path: 文件路径
          - start_line: 起始行号
          - end_line: 结束行号
          - similarity_score: 相似度分数
          - metadata: 元数据（可能包含 section_title, chunk_index, page_number 等）
        
        返回：
        - Citation 对象
        """
        metadata = chunk_data.get("metadata", {})
        
        # 从 metadata 中提取额外字段
        section_title = metadata.get("section_title") or chunk_data.get("section_title")
        chunk_index = metadata.get("chunk_index") or chunk_data.get("chunk_index")
        page_number = metadata.get("page_number") or chunk_data.get("page_number")
        vector_id = metadata.get("vector_id") or chunk_data.get("vector_id")
        file_id = metadata.get("file_id") or chunk_data.get("file_id")
        
        # 构建内容摘要
        content = chunk_data.get("content", "")
        snippet = self._build_snippet(content)
        
        # 根据相似度调整证据状态
        similarity = chunk_data.get("similarity_score", 0.0)
        if evidence_status == EvidenceStatus.CONFIRMED_FACT:
            if similarity < self.MIN_CONFIRMED_SIMILARITY:
                evidence_status = EvidenceStatus.REASONABLE_INFERENCE
                logger.debug(
                    f"相似度 {similarity:.2f} 低于阈值 {self.MIN_CONFIRMED_SIMILARITY}，"
                    f"标记为 Reasonable Inference: {chunk_data.get('file_name', 'unknown')}"
                )
        
        citation = Citation(
            # 必填字段
            file_name=chunk_data.get("file_name"),
            file_path=chunk_data.get("file_path"),
            section_title=section_title,
            chunk_index=chunk_index,
            page_number=page_number,
            start_line=chunk_data.get("start_line"),
            end_line=chunk_data.get("end_line"),
            snippet=snippet,
            similarity_score=similarity,
            
            # 内部字段
            chunk_id=chunk_data.get("chunk_id"),
            vector_id=vector_id,
            file_id=file_id,
            evidence_status=evidence_status,
            
            # 元数据
            metadata=metadata,
        )
        
        logger.debug(
            f"构建 Citation: file={citation.file_name}, "
            f"similarity={citation.similarity_score:.2f}, "
            f"status={citation.evidence_status.value}"
        )
        
        return citation
    
    def build_citations_from_retrieval(
        self,
        retrieval_chunks: List[Dict[str, Any]]
    ) -> List[Citation]:
        """
        从检索结果列表构建 Citation 列表
        
        参数：
        - retrieval_chunks: 检索片段列表
        
        返回：
        - Citation 列表
        """
        citations: List[Citation] = []
        
        for chunk in retrieval_chunks:
            try:
                citation = self.build_citation_from_chunk(chunk)
                citations.append(citation)
            except Exception as e:
                logger.warning(f"构建 Citation 失败: {e}")
                continue
        
        logger.info(f"从 {len(retrieval_chunks)} 个检索片段构建了 {len(citations)} 个 Citation")
        
        return citations
    
    def bind_citations_to_answer(
        self,
        answer_content: str,
        citations: List[Citation],
        similarity_threshold: float = 0.5
    ) -> BindResult:
        """
        将引用绑定到 AI 回答
        
        核心逻辑：
        1. 过滤掉相似度低于阈值的引用
        2. 按证据状态分组
        3. 统计各类引用数量
        
        注意：
        - 这里不做语义匹配（那是 LLM 的责任）
        - 只负责将检索到的引用整理并标记证据状态
        - LLM 应该在回答中明确标注哪些内容来自哪些引用
        
        参数：
        - answer_content: AI 回答内容
        - citations: Citation 列表
        - similarity_threshold: 相似度阈值
        
        返回：
        - BindResult 绑定结果
        """
        if not citations:
            logger.warning("没有可用的 Citation 进行绑定")
            return BindResult(
                success=True,
                citations=[],
                confirmed_citations=[],
                inferred_citations=[],
                unknown_citations=[],
                total_citations=0,
                confirmed_count=0,
                inferred_count=0,
                unknown_count=0,
                error_message="没有可用的引用来源"
            )
        
        # 过滤相似度低于阈值的引用
        filtered_citations = [
            c for c in citations 
            if c.similarity_score >= similarity_threshold
        ]
        
        removed_count = len(citations) - len(filtered_citations)
        if removed_count > 0:
            logger.info(
                f"过滤掉 {removed_count} 个相似度低于 {similarity_threshold} 的 Citation"
            )
        
        # 按证据状态分组
        confirmed: List[Citation] = []
        inferred: List[Citation] = []
        unknown: List[Citation] = []
        
        for citation in filtered_citations:
            if citation.evidence_status == EvidenceStatus.CONFIRMED_FACT:
                confirmed.append(citation)
            elif citation.evidence_status == EvidenceStatus.REASONABLE_INFERENCE:
                inferred.append(citation)
            else:
                unknown.append(citation)
        
        # 统计
        total = len(filtered_citations)
        
        logger.info(
            f"Citation 绑定完成: "
            f"total={total}, "
            f"confirmed={len(confirmed)}, "
            f"inferred={len(inferred)}, "
            f"unknown={len(unknown)}"
        )
        
        return BindResult(
            success=True,
            citations=filtered_citations,
            confirmed_citations=confirmed,
            inferred_citations=inferred,
            unknown_citations=unknown,
            total_citations=total,
            confirmed_count=len(confirmed),
            inferred_count=len(inferred),
            unknown_count=len(unknown),
        )
    
    def mark_inference_citation(
        self,
        citation: Citation,
        reason: str = ""
    ) -> Citation:
        """
        将引用标记为 Reasonable Inference
        
        用于：
        - 基于上下文推断，但没有直接证据的内容
        - 相似度较低但仍可能相关的片段
        
        参数：
        - citation: 原始 Citation
        - reason: 标记原因
        
        返回：
        - 更新后的 Citation
        """
        citation.evidence_status = EvidenceStatus.REASONABLE_INFERENCE
        citation.metadata["inference_reason"] = reason
        
        logger.debug(
            f"标记 Citation 为 Reasonable Inference: "
            f"file={citation.file_name}, reason={reason}"
        )
        
        return citation
    
    def mark_unknown_citation(
        self,
        citation: Citation,
        reason: str = ""
    ) -> Citation:
        """
        将引用标记为 Unknown
        
        用于：
        - 资料不足，无法确认
        - 相似度极低的片段
        
        参数：
        - citation: 原始 Citation
        - reason: 标记原因
        
        返回：
        - 更新后的 Citation
        """
        citation.evidence_status = EvidenceStatus.UNKNOWN
        citation.metadata["unknown_reason"] = reason
        
        logger.debug(
            f"标记 Citation 为 Unknown: "
            f"file={citation.file_name}, reason={reason}"
        )
        
        return citation
    
    def create_unknown_placeholder(
        self,
        reason: str = "资料不足"
    ) -> Citation:
        """
        创建一个表示"资料不足"的占位 Citation
        
        用于：
        - 没有找到任何相关引用时
        - 需要明确标记某些内容为未知时
        
        注意：
        - 这不是伪造引用，而是明确标记为 Unknown
        - 前端应该特殊处理这种 Citation
        
        参数：
        - reason: 原因说明
        
        返回：
        - Unknown 状态的 Citation
        """
        return Citation(
            file_name=None,
            file_path=None,
            section_title=None,
            chunk_index=None,
            page_number=None,
            start_line=None,
            end_line=None,
            snippet=f"[资料不足] {reason}",
            similarity_score=0.0,
            chunk_id=None,
            vector_id=None,
            file_id=None,
            evidence_status=EvidenceStatus.UNKNOWN,
            metadata={"reason": reason},
        )
    
    def _build_snippet(self, content: str) -> str:
        """
        构建内容摘要
        
        规则：
        1. 去除多余的空白字符
        2. 限制最大长度
        3. 如果截断，添加省略号
        
        参数：
        - content: 原始内容
        
        返回：
        - 内容摘要
        """
        if not content:
            return ""
        
        # 去除多余空白
        snippet = re.sub(r'\s+', ' ', content).strip()
        
        # 限制长度
        if len(snippet) > self.SNIPPET_MAX_LENGTH:
            snippet = snippet[:self.SNIPPET_MAX_LENGTH - 3] + "..."
        
        return snippet
    
    def validate_citation(self, citation: Citation) -> Tuple[bool, List[str]]:
        """
        验证 Citation 是否符合规范
        
        检查项：
        1. 不允许伪造（必须有 file_name 或 file_path，或明确标记为 Unknown）
        2. 不允许简化（如果有行号应该包含）
        3. 必须有 snippet
        
        参数：
        - citation: 待验证的 Citation
        
        返回：
        - (是否有效, 问题列表)
        """
        issues: List[str] = []
        
        # Unknown 状态的 Citation 是允许的
        if citation.evidence_status == EvidenceStatus.UNKNOWN:
            if not citation.snippet and "资料不足" not in str(citation.snippet):
                issues.append("Unknown 状态的 Citation 应该有原因说明")
            return len(issues) == 0, issues
        
        # 非 Unknown 状态必须有来源标识
        if not citation.file_name and not citation.file_path:
            issues.append("Citation 缺少文件名或文件路径")
        
        # 必须有 snippet
        if not citation.snippet:
            issues.append("Citation 缺少内容摘要（snippet）")
        
        # 检查是否过于简化
        if citation.file_name and not citation.file_path and not citation.start_line:
            # 只有文件名，没有路径或行号
            # 这不是错误，但可能需要警告
            logger.warning(
                f"Citation 可能过于简化: "
                f"只有文件名 {citation.file_name}，缺少路径或行号"
            )
        
        return len(issues) == 0, issues
    
    def validate_citations(self, citations: List[Citation]) -> Tuple[bool, Dict[str, List[str]]]:
        """
        验证 Citation 列表
        
        返回：
        - (是否全部有效, {citation标识: 问题列表})
        """
        all_valid = True
        all_issues: Dict[str, List[str]] = {}
        
        for i, citation in enumerate(citations):
            valid, issues = self.validate_citation(citation)
            
            if not valid:
                all_valid = False
                key = citation.file_name or f"citation_{i}"
                all_issues[key] = issues
        
        return all_valid, all_issues


# ========================================
# 便捷函数
# ========================================

_citation_binder_instance: Optional[CitationBinder] = None


def get_citation_binder() -> CitationBinder:
    """
    获取 Citation Binder 单例
    """
    global _citation_binder_instance
    if _citation_binder_instance is None:
        _citation_binder_instance = CitationBinder()
    return _citation_binder_instance


def reset_citation_binder():
    """
    重置 Citation Binder 实例（用于测试）
    """
    global _citation_binder_instance
    _citation_binder_instance = None
