# ========================================
# Project Insight Copilot v0.2
# Guardrail Checker - Agent 自检机制
# ========================================
# 职责：
# 1. 定义 Guardrail 检查项数据结构
# 2. 执行轻量自检，检查 AI 回答是否符合 Guardrail 规范
# 3. 判断是否需要重写或降级置信度
# 4. 提供重写/降级策略
# ========================================
# 遵循文档：
# - 03_Agent_Guardrail_AI实现版.md 第 5.8 节 Agent 自检流程
# - 03_Agent_Guardrail_AI实现版.md 第 5.3 节 证据等级
# - 03_Agent_Guardrail_AI实现版.md 第 5.5 节 资料健康度相关约束
# - 04_QA_测试验收版.md 第 6.4 节 AI 可信度测试
# ========================================

import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime

from app.services.citation_binder import Citation, EvidenceStatus


# ========================================
# 日志配置
# ========================================
logger = logging.getLogger(__name__)


# ========================================
# 枚举定义
# ========================================

class RevisionAction(str, Enum):
    """
    重写/降级动作枚举
    
    根据 Guardrail 检查结果决定采取的动作：
    - NO_ACTION: 无需修改，直接返回
    - DOWNGRADE_CONFIDENCE: 降低置信度，添加警告提示
    - ADD_MATERIAL_WARNING: 添加资料健康度警告
    - DECLARE_UNKNOWN: 声明资料不足，无法回答
    - NEED_REVISION: 需要重写回答
    """
    NO_ACTION = "no_action"
    DOWNGRADE_CONFIDENCE = "downgrade_confidence"
    ADD_MATERIAL_WARNING = "add_material_warning"
    DECLARE_UNKNOWN = "declare_unknown"
    NEED_REVISION = "need_revision"


class ClaimStatus(str, Enum):
    """
    声明状态枚举
    
    用于标记回答中的声明状态：
    - SUPPORTED: 有引用支持
    - INFERRED: 推断内容（标记了推断）
    - UNKNOWN: 明确标记为未知
    - UNSUPPORTED: 无引用支持的强结论
    """
    SUPPORTED = "supported"
    INFERRED = "inferred"
    UNKNOWN = "unknown"
    UNSUPPORTED = "unsupported"


# ========================================
# 数据类定义
# ========================================

@dataclass
class GuardrailCheckResult:
    """
    Guardrail 检查结果
    
    对应 03_Agent_Guardrail_AI实现版.md 第 5.8 节的自检结构：
    {
      "has_unsupported_claims": true,
      "missing_citations": [],
      "inference_marked": true,
      "unknowns_declared": true,
      "material_health_warning_included": true,
      "needs_revision": true
    }
    """
    
    # 基本检查结果
    has_unsupported_claims: bool = False
    missing_citations: List[str] = field(default_factory=list)
    inference_marked: bool = True
    unknowns_declared: bool = True
    material_health_warning_included: bool = True
    needs_revision: bool = False
    
    # 扩展字段：详细检查信息
    check_timestamp: datetime = field(default_factory=datetime.now)
    unsupported_claims_details: List[Dict[str, Any]] = field(default_factory=list)
    missing_citations_details: List[Dict[str, Any]] = field(default_factory=list)
    inferred_claims_count: int = 0
    unknown_claims_count: int = 0
    supported_claims_count: int = 0
    
    # 资料健康度相关
    material_health_score: Optional[int] = None
    material_health_threshold: int = 60
    is_health_low: bool = False
    
    # 置信度相关
    original_confidence: str = "high"
    recommended_confidence: str = "high"
    confidence_downgrade_needed: bool = False
    
    # 问题摘要
    issues_summary: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典格式（符合文档中定义的 JSON 结构）
        """
        return {
            "has_unsupported_claims": self.has_unsupported_claims,
            "missing_citations": self.missing_citations,
            "inference_marked": self.inference_marked,
            "unknowns_declared": self.unknowns_declared,
            "material_health_warning_included": self.material_health_warning_included,
            "needs_revision": self.needs_revision,
        }
    
    def to_full_dict(self) -> Dict[str, Any]:
        """
        转换为完整字典格式（包含所有扩展字段）
        """
        return {
            **self.to_dict(),
            "check_timestamp": self.check_timestamp.isoformat(),
            "unsupported_claims_details": self.unsupported_claims_details,
            "missing_citations_details": self.missing_citations_details,
            "inferred_claims_count": self.inferred_claims_count,
            "unknown_claims_count": self.unknown_claims_count,
            "supported_claims_count": self.supported_claims_count,
            "material_health_score": self.material_health_score,
            "material_health_threshold": self.material_health_threshold,
            "is_health_low": self.is_health_low,
            "original_confidence": self.original_confidence,
            "recommended_confidence": self.recommended_confidence,
            "confidence_downgrade_needed": self.confidence_downgrade_needed,
            "issues_summary": self.issues_summary,
        }


@dataclass
class ClaimAnalysis:
    """
    单个声明的分析结果
    """
    text: str
    status: ClaimStatus
    has_citation: bool = False
    citation_source: Optional[str] = None
    is_inference: bool = False
    is_unknown: bool = False
    is_strong_claim: bool = False
    warning_messages: List[str] = field(default_factory=list)


@dataclass
class DowngradeResult:
    """
    置信度降级结果
    """
    success: bool
    action: RevisionAction
    original_answer: str
    modified_answer: str
    warning_added: str = ""
    confidence_downgraded: bool = False
    unknown_declared: bool = False


# ========================================
# Guardrail Checker 服务类
# ========================================

class GuardrailChecker:
    """
    Guardrail 检查器服务
    
    核心功能：
    1. 检查回答中是否存在 unsupported claims
    2. 检查关键结论是否缺少 citation
    3. 检查是否区分事实 / 推断 / 未知
    4. 检查资料健康度低时是否降低置信度
    5. 检查是否声明资料不足
    6. 判断是否需要重写
    
    遵循原则：
    - 不允许 unsupported claims 作为强结论展示
    - 自检结果不能只停留在日志里
    - 需要重写时应触发重写或返回低可信提示
    """
    
    # 资料健康度阈值（低于此值视为低健康度）
    MATERIAL_HEALTH_THRESHOLD = 60
    
    # 强结论关键词模式（用于检测是否为强结论）
    STRONG_CLAIM_PATTERNS = [
        r'确认', r'确定', r'肯定', r'必然', r'一定', r'必须',
        r'毫无疑问', r'毋庸置疑', r'事实是', r'实际上',
        r'confirmed', r'definitely', r'certainly', r'must',
        r'will definitely', r'is definitely', r'are definitely',
    ]
    
    # 推断标记关键词
    INFERENCE_MARKERS = [
        r'推断', r'推测', r'可能', r'也许', r'或许', r'大概',
        r'合理推断', r'根据...推断', r'基于...推断',
        r'inference', r'inferred', r'probably', r'likely',
        r'maybe', r'perhaps', r'could be', r'might be',
    ]
    
    # 未知/资料不足标记关键词
    UNKNOWN_MARKERS = [
        r'资料不足', r'无法确认', r'无法判断', r'不确定',
        r'unknown', r'insufficient', r'cannot confirm',
        r'not enough evidence', r'lack of evidence',
    ]
    
    # 引用格式模式
    CITATION_PATTERNS = [
        r'\[[^\]]+\]\s*\([^)]+\)',  # Markdown 引用格式 [text](url)
        r'引用[：:]\s*[^\n]+',       # 中文引用格式 引用：xxx
        r'来源[：:]\s*[^\n]+',       # 来源格式 来源：xxx
        r'文件[：:]\s*[^\n]+',       # 文件格式 文件：xxx
        r'行[：:]\s*\d+[-\s]?\d*',   # 行号格式 行：10-20
    ]
    
    # 资料健康度警告模式
    MATERIAL_HEALTH_WARNING_PATTERNS = [
        r'资料健康度', r'健康度.*低', r'健康度.*不足',
        r'material health', r'health score.*low',
        r'可能导致分析偏差', r'不足以支持', r'初步梳理',
        r'不能作为最终结论',
    ]
    
    # 问题类型关键词（用于检测关键结论）
    KEY_CONCLUSION_PATTERNS = [
        r'## 结论摘要', r'## 已确认信息', r'## 调用链',
        r'## 风险', r'## 问题', r'## 建议',
        r'结论[：:]', r'总结[：:]', r'因此', r'所以',
    ]
    
    def __init__(self):
        """
        初始化 Guardrail Checker
        """
        logger.info("Guardrail Checker 服务初始化完成")
        
        # 资料健康度阈值
        self.material_health_threshold = self.MATERIAL_HEALTH_THRESHOLD
        
        # 编译正则表达式模式
        self._strong_claim_pattern = re.compile('|'.join(self.STRONG_CLAIM_PATTERNS), re.IGNORECASE)
        self._inference_pattern = re.compile('|'.join(self.INFERENCE_MARKERS), re.IGNORECASE)
        self._unknown_pattern = re.compile('|'.join(self.UNKNOWN_MARKERS), re.IGNORECASE)
        self._citation_pattern = re.compile('|'.join(self.CITATION_PATTERNS), re.IGNORECASE)
        self._health_warning_pattern = re.compile('|'.join(self.MATERIAL_HEALTH_WARNING_PATTERNS), re.IGNORECASE)
        self._key_conclusion_pattern = re.compile('|'.join(self.KEY_CONCLUSION_PATTERNS), re.IGNORECASE)
    
    # ========================================
    # 核心检查方法
    # ========================================
    
    def check(
        self,
        answer_content: str,
        citations: List[Citation],
        material_health_score: Optional[int] = None,
        original_confidence: str = "high",
    ) -> GuardrailCheckResult:
        """
        执行完整的 Guardrail 检查
        
        参数：
        - answer_content: AI 回答内容
        - citations: 引用列表
        - material_health_score: 资料健康度评分（可选）
        - original_confidence: 原始置信度（high/medium/low）
        
        返回：
        - GuardrailCheckResult: 检查结果
        """
        logger.info("开始执行 Guardrail 检查")
        
        # 初始化检查结果
        result = GuardrailCheckResult(
            material_health_score=material_health_score,
            original_confidence=original_confidence,
            recommended_confidence=original_confidence,
        )
        
        # 检查 1: 是否存在 unsupported claims
        unsupported_claims = self._check_unsupported_claims(answer_content, citations)
        result.has_unsupported_claims = len(unsupported_claims) > 0
        result.unsupported_claims_details = unsupported_claims
        
        # 检查 2: 关键结论是否缺少 citation
        missing_citations = self._check_missing_citations(answer_content, citations)
        result.missing_citations = [mc.get("conclusion", "") for mc in missing_citations]
        result.missing_citations_details = missing_citations
        
        # 检查 3: 是否区分事实 / 推断 / 未知
        inference_check = self._check_inference_marked(answer_content)
        result.inference_marked = inference_check["inference_marked"]
        result.inferred_claims_count = inference_check["inferred_count"]
        result.supported_claims_count = inference_check["supported_count"]
        
        # 检查 4: 是否声明资料不足
        unknown_check = self._check_unknowns_declared(answer_content)
        result.unknowns_declared = unknown_check["unknowns_declared"]
        result.unknown_claims_count = unknown_check["unknown_count"]
        
        # 检查 5: 资料健康度低时是否有警告
        if material_health_score is not None:
            health_check = self._check_material_health_warning(
                answer_content, 
                material_health_score
            )
            result.material_health_warning_included = health_check["warning_included"]
            result.is_health_low = health_check["is_health_low"]
            result.confidence_downgrade_needed = health_check["downgrade_needed"]
            
            # 计算推荐置信度
            if health_check["downgrade_needed"]:
                if original_confidence == "high":
                    result.recommended_confidence = "medium"
                elif original_confidence == "medium":
                    result.recommended_confidence = "low"
        else:
            # 如果没有健康度信息，默认认为有警告（保守策略）
            result.material_health_warning_included = True
        
        # 检查 6: 是否需要重写
        result.needs_revision = self._determine_needs_revision(result)
        
        # 生成问题摘要
        result.issues_summary = self._generate_issues_summary(result)
        
        # 记录检查结果
        if result.needs_revision:
            logger.warning(
                f"Guardrail 检查发现需要重写: "
                f"unsupported={result.has_unsupported_claims}, "
                f"missing_citations={len(result.missing_citations)}, "
                f"needs_revision={result.needs_revision}"
            )
        else:
            logger.info(
                f"Guardrail 检查通过: "
                f"unsupported={result.has_unsupported_claims}, "
                f"needs_revision={result.needs_revision}"
            )
        
        return result
    
    # ========================================
    # 单项检查方法
    # ========================================
    
    def _check_unsupported_claims(
        self,
        answer_content: str,
        citations: List[Citation]
    ) -> List[Dict[str, Any]]:
        """
        检查是否存在 unsupported claims（无引用支持的强结论）
        
        检测逻辑：
        1. 识别回答中的强结论语句
        2. 检查这些语句是否有引用支持
        3. 没有引用支持的强结论即为 unsupported claim
        """
        unsupported: List[Dict[str, Any]] = []
        
        # 将回答按段落分割
        paragraphs = self._split_into_paragraphs(answer_content)
        
        for i, para in enumerate(paragraphs):
            # 检查是否包含强结论关键词
            if self._strong_claim_pattern.search(para):
                # 检查是否有引用支持
                has_citation = self._has_citation_in_context(para, answer_content, citations)
                
                if not has_citation:
                    # 检查是否标记为推断
                    is_inference = bool(self._inference_pattern.search(para))
                    
                    # 只有未标记为推断的强结论才是 unsupported
                    if not is_inference:
                        unsupported.append({
                            "paragraph_index": i,
                            "text": para[:200] if len(para) > 200 else para,
                            "reason": "强结论缺少引用支持，且未标记为推断",
                            "is_strong_claim": True,
                            "has_citation": False,
                            "is_inference": False,
                        })
        
        return unsupported
    
    def _check_missing_citations(
        self,
        answer_content: str,
        citations: List[Citation]
    ) -> List[Dict[str, Any]]:
        """
        检查关键结论是否缺少 citation
        
        检测逻辑：
        1. 识别回答中的关键结论部分（如"已确认信息"、"结论摘要"等）
        2. 检查这些部分中的结论是否有引用绑定
        """
        missing: List[Dict[str, Any]] = []
        
        # 提取关键结论部分
        key_sections = self._extract_key_conclusion_sections(answer_content)
        
        for section in key_sections:
            section_name = section.get("name", "")
            section_content = section.get("content", "")
            
            # 分析该部分中的声明
            claims = self._analyze_claims_in_section(section_content, citations)
            
            for claim in claims:
                if claim.status == ClaimStatus.UNSUPPORTED:
                    missing.append({
                        "section": section_name,
                        "conclusion": claim.text[:150] if len(claim.text) > 150 else claim.text,
                        "reason": claim.warning_messages,
                        "is_strong_claim": claim.is_strong_claim,
                    })
        
        return missing
    
    def _check_inference_marked(self, answer_content: str) -> Dict[str, Any]:
        """
        检查是否正确标记推断内容
        
        返回：
        - inference_marked: 是否所有推断都已标记
        - inferred_count: 推断内容数量
        - supported_count: 已确认内容数量
        """
        # 简单实现：检查回答中是否包含推断标记
        # 更复杂的实现可以使用 NLP 分析
        
        has_inference_marker = bool(self._inference_pattern.search(answer_content))
        has_confirmed_section = "已确认信息" in answer_content or "confirmed" in answer_content.lower()
        
        # 统计推断和已确认内容
        inferred_count = len(re.findall(r'## 合理推断', answer_content))
        supported_count = len(re.findall(r'## 已确认信息', answer_content))
        
        # 如果没有推断内容，也视为已标记（因为没有需要标记的）
        if not has_inference_marker and "合理推断" not in answer_content:
            # 检查是否有需要标记但未标记的内容
            # 简单策略：如果有强结论但没有引用，可能需要标记为推断
            return {
                "inference_marked": True,  # 默认通过，除非有明显问题
                "inferred_count": inferred_count,
                "supported_count": supported_count,
            }
        
        return {
            "inference_marked": has_inference_marker or has_confirmed_section,
            "inferred_count": max(inferred_count, 1 if has_inference_marker else 0),
            "supported_count": max(supported_count, 1 if has_confirmed_section else 0),
        }
    
    def _check_unknowns_declared(self, answer_content: str) -> Dict[str, Any]:
        """
        检查是否声明资料不足
        
        返回：
        - unknowns_declared: 是否正确声明了资料不足
        - unknown_count: 资料不足声明数量
        """
        has_unknown_marker = bool(self._unknown_pattern.search(answer_content))
        has_unknown_section = "资料不足" in answer_content or "unknown" in answer_content.lower()
        
        # 统计资料不足部分
        unknown_count = len(re.findall(r'## 资料不足', answer_content))
        
        return {
            "unknowns_declared": has_unknown_marker or has_unknown_section,
            "unknown_count": max(unknown_count, 1 if has_unknown_marker else 0),
        }
    
    def _check_material_health_warning(
        self,
        answer_content: str,
        material_health_score: int
    ) -> Dict[str, Any]:
        """
        检查资料健康度低时是否有警告
        
        参数：
        - answer_content: 回答内容
        - material_health_score: 资料健康度评分
        
        返回：
        - warning_included: 是否包含健康度警告
        - is_health_low: 健康度是否低于阈值
        - downgrade_needed: 是否需要降低置信度
        """
        is_health_low = material_health_score < self.material_health_threshold
        warning_included = bool(self._health_warning_pattern.search(answer_content))
        
        # 如果健康度低但没有警告，则需要降级
        downgrade_needed = is_health_low and not warning_included
        
        return {
            "warning_included": warning_included,
            "is_health_low": is_health_low,
            "downgrade_needed": downgrade_needed,
        }
    
    def _determine_needs_revision(self, result: GuardrailCheckResult) -> bool:
        """
        判断是否需要重写
        
        重写条件：
        1. 存在 unsupported claims（强结论无引用且未标记为推断）
        2. 关键结论缺少 citation
        3. 没有正确标记推断内容
        4. 资料健康度低且没有警告
        5. 置信度需要降级但没有处理
        """
        # 条件 1: 存在 unsupported claims
        if result.has_unsupported_claims:
            return True
        
        # 条件 2: 关键结论缺少 citation（超过阈值）
        if len(result.missing_citations) >= 2:
            return True
        
        # 条件 3: 没有正确标记推断内容
        if not result.inference_marked and result.inferred_claims_count > 0:
            return True
        
        # 条件 4: 资料健康度低且没有警告
        if result.is_health_low and not result.material_health_warning_included:
            return True
        
        # 条件 5: 置信度需要降级
        if result.confidence_downgrade_needed:
            return True
        
        return False
    
    # ========================================
    # 辅助方法
    # ========================================
    
    def _split_into_paragraphs(self, text: str) -> List[str]:
        """
        将文本分割为段落
        """
        # 按空行分割
        paragraphs = re.split(r'\n\s*\n', text)
        # 过滤空段落
        return [p.strip() for p in paragraphs if p.strip()]
    
    def _has_citation_in_context(
        self,
        paragraph: str,
        full_text: str,
        citations: List[Citation]
    ) -> bool:
        """
        检查段落上下文是否有引用支持
        
        检测逻辑：
        1. 检查段落中是否有引用标记
        2. 检查引用列表中是否有与段落内容相关的引用
        """
        # 检查段落中是否有引用格式
        if self._citation_pattern.search(paragraph):
            return True
        
        # 检查是否有引用标记符号
        if re.search(r'\[\d+\]', paragraph):
            return True
        
        # 检查引用列表（简化版：只要有引用就认为可能有支持）
        # 更复杂的实现可以做语义匹配
        if citations:
            # 检查引用的 snippet 是否与段落内容有重叠
            para_lower = paragraph.lower()
            for citation in citations:
                if citation.snippet:
                    snippet_lower = citation.snippet.lower()
                    # 简单关键词匹配
                    # 提取段落中的关键词（名词短语）
                    # 这里简化为：如果引用存在且段落不是明显的强结论，视为有潜在支持
                    if not self._strong_claim_pattern.search(paragraph):
                        return True
        
        return False
    
    def _extract_key_conclusion_sections(self, text: str) -> List[Dict[str, Any]]:
        """
        提取关键结论部分
        
        识别以下部分：
        - 结论摘要
        - 已确认信息
        - 调用链分析
        - 风险分析
        """
        sections = []
        
        # 使用正则表达式匹配 Markdown 标题
        # 匹配 ## 标题 格式
        pattern = r'##\s+([^\n]+)\n(.*?)(?=\n##\s+|\Z)'
        
        matches = re.findall(pattern, text, re.DOTALL)
        
        key_section_names = [
            '结论摘要', '已确认信息', '调用链', '风险',
            'conclusion', 'confirmed', 'call chain', 'risk'
        ]
        
        for title, content in matches:
            title_lower = title.lower().strip()
            is_key_section = any(
                key_name.lower() in title_lower 
                for key_name in key_section_names
            )
            
            if is_key_section:
                sections.append({
                    "name": title.strip(),
                    "content": content.strip(),
                })
        
        return sections
    
    def _analyze_claims_in_section(
        self,
        section_content: str,
        citations: List[Citation]
    ) -> List[ClaimAnalysis]:
        """
        分析章节中的声明
        """
        claims: List[ClaimAnalysis] = []
        
        # 按列表项分割
        items = re.split(r'\n\s*[-*•]\s+', section_content)
        
        for item in items:
            item = item.strip()
            if not item:
                continue
            
            # 分析声明状态
            status = ClaimStatus.SUPPORTED
            warnings = []
            
            # 检查是否有引用
            has_citation = bool(self._citation_pattern.search(item)) or bool(re.search(r'\[\d+\]', item))
            
            # 检查是否为推断
            is_inference = bool(self._inference_pattern.search(item))
            
            # 检查是否为未知
            is_unknown = bool(self._unknown_pattern.search(item))
            
            # 检查是否为强结论
            is_strong_claim = bool(self._strong_claim_pattern.search(item))
            
            # 确定状态
            if is_unknown:
                status = ClaimStatus.UNKNOWN
            elif is_inference:
                status = ClaimStatus.INFERRED
            elif has_citation or citations:
                status = ClaimStatus.SUPPORTED
            else:
                # 没有引用也没有标记
                if is_strong_claim:
                    status = ClaimStatus.UNSUPPORTED
                    warnings.append("强结论缺少引用支持")
                else:
                    status = ClaimStatus.INFERRED  # 非强结论视为推断
            
            claims.append(ClaimAnalysis(
                text=item,
                status=status,
                has_citation=has_citation,
                is_inference=is_inference,
                is_unknown=is_unknown,
                is_strong_claim=is_strong_claim,
                warning_messages=warnings,
            ))
        
        return claims
    
    def _generate_issues_summary(self, result: GuardrailCheckResult) -> List[str]:
        """
        生成问题摘要列表
        """
        issues = []
        
        if result.has_unsupported_claims:
            issues.append(f"存在 {len(result.unsupported_claims_details)} 个无引用支持的强结论")
        
        if result.missing_citations:
            issues.append(f"关键结论缺少 {len(result.missing_citations)} 个引用")
        
        if not result.inference_marked:
            issues.append("推断内容未正确标记")
        
        if not result.unknowns_declared and result.unknown_claims_count == 0:
            # 只有当存在应该声明但未声明时才添加问题
            pass
        
        if result.is_health_low and not result.material_health_warning_included:
            issues.append(f"资料健康度低({result.material_health_score})，但未包含健康度警告")
        
        if result.confidence_downgrade_needed:
            issues.append(f"置信度需要从 {result.original_confidence} 降级到 {result.recommended_confidence}")
        
        return issues


# ========================================
# 回答重写/降级服务
# ========================================

class AnswerRewriter:
    """
    回答重写/降级服务
    
    当 Guardrail 检查发现问题时，提供以下策略：
    1. DOWNGRADE_CONFIDENCE: 降低置信度，添加警告提示
    2. ADD_MATERIAL_WARNING: 添加资料健康度警告
    3. DECLARE_UNKNOWN: 声明资料不足，无法回答
    4. NEED_REVISION: 需要重写回答（返回低可信提示）
    """
    
    # 低置信度警告模板
    LOW_CONFIDENCE_WARNING = """
⚠️ **低置信度提示**
以下回答基于不完整的资料分析，部分结论可能存在偏差。
请谨慎参考，建议补充相关资料后重新提问。
"""
    
    # 资料健康度警告模板
    MATERIAL_HEALTH_WARNING_TEMPLATE = """
⚠️ **资料健康度警告**
当前项目资料健康度评分为 {health_score}/100，低于推荐阈值 60/100。

**可能的影响：**
- 部分结论可能缺少足够的证据支持
- 调用链分析可能不完整或不准确
- 风险评估可能存在偏差

**建议：**
- 补充需求文档、设计文档、代码说明等关键资料
- 确认文档已完成解析和索引
- 针对具体问题提供更明确的上下文
"""
    
    # 资料不足声明模板
    INSUFFICIENT_MATERIAL_DECLARATION = """
## 资料不足声明

当前项目资料不足以支持对该问题的高置信度回答。

**检测到的问题：**
{issues}

**建议操作：**
1. 上传相关的项目文档（需求文档、设计文档、代码说明等）
2. 确认文档已成功解析和索引
3. 检查资料健康度报告，了解当前资料覆盖情况
4. 使用更具体的关键词重新提问

如需继续分析，系统将提供低置信度的初步推测，但这些内容**不能作为确定结论**。
"""
    
    def __init__(self, checker: Optional[GuardrailChecker] = None):
        """
        初始化回答重写服务
        
        参数：
        - checker: GuardrailChecker 实例（可选）
        """
        self.checker = checker or GuardrailChecker()
        logger.info("Answer Rewriter 服务初始化完成")
    
    def determine_action(
        self,
        check_result: GuardrailCheckResult
    ) -> Tuple[RevisionAction, str]:
        """
        根据检查结果决定采取的动作
        
        返回：
        - (动作类型, 动作说明)
        """
        # 优先级从高到低
        
        # 1. 存在 unsupported claims（强结论无引用）
        if check_result.has_unsupported_claims:
            return (
                RevisionAction.NEED_REVISION,
                f"存在 {len(check_result.unsupported_claims_details)} 个无引用支持的强结论，需要重写"
            )
        
        # 2. 关键结论缺少多个引用
        if len(check_result.missing_citations) >= 2:
            return (
                RevisionAction.DOWNGRADE_CONFIDENCE,
                f"关键结论缺少 {len(check_result.missing_citations)} 个引用，降低置信度"
            )
        
        # 3. 资料健康度低且没有警告
        if check_result.is_health_low and not check_result.material_health_warning_included:
            return (
                RevisionAction.ADD_MATERIAL_WARNING,
                f"资料健康度低({check_result.material_health_score})，需要添加健康度警告"
            )
        
        # 4. 置信度需要降级
        if check_result.confidence_downgrade_needed:
            return (
                RevisionAction.DOWNGRADE_CONFIDENCE,
                f"置信度需要从 {check_result.original_confidence} 降级到 {check_result.recommended_confidence}"
            )
        
        # 5. 没有问题
        return (
            RevisionAction.NO_ACTION,
            "检查通过，无需修改"
        )
    
    def apply_action(
        self,
        original_answer: str,
        action: RevisionAction,
        check_result: GuardrailCheckResult,
    ) -> DowngradeResult:
        """
        应用指定的动作到回答
        
        参数：
        - original_answer: 原始回答
        - action: 要执行的动作
        - check_result: Guardrail 检查结果
        
        返回：
        - DowngradeResult: 处理结果
        """
        logger.info(f"应用动作: {action.value}")
        
        if action == RevisionAction.NO_ACTION:
            return DowngradeResult(
                success=True,
                action=action,
                original_answer=original_answer,
                modified_answer=original_answer,
            )
        
        modified_answer = original_answer
        warning_added = ""
        confidence_downgraded = False
        unknown_declared = False
        
        # 添加资料健康度警告
        if action == RevisionAction.ADD_MATERIAL_WARNING:
            warning = self.MATERIAL_HEALTH_WARNING_TEMPLATE.format(
                health_score=check_result.material_health_score or "未知"
            )
            modified_answer = self._prepend_warning(modified_answer, warning)
            warning_added = "资料健康度警告"
        
        # 降低置信度
        if action == RevisionAction.DOWNGRADE_CONFIDENCE:
            # 添加低置信度警告
            modified_answer = self._prepend_warning(modified_answer, self.LOW_CONFIDENCE_WARNING)
            warning_added = "低置信度提示"
            confidence_downgraded = True
            
            # 如果有资料健康度问题，也添加健康度警告
            if check_result.is_health_low:
                health_warning = self.MATERIAL_HEALTH_WARNING_TEMPLATE.format(
                    health_score=check_result.material_health_score or "未知"
                )
                modified_answer = self._prepend_warning(modified_answer, health_warning)
        
        # 声明资料不足
        if action == RevisionAction.DECLARE_UNKNOWN:
            issues_text = "\n".join([f"- {issue}" for issue in check_result.issues_summary])
            declaration = self.INSUFFICIENT_MATERIAL_DECLARATION.format(issues=issues_text or "- 未检测到具体问题")
            modified_answer = declaration + "\n\n---\n\n" + modified_answer
            unknown_declared = True
            warning_added = "资料不足声明"
        
        # 需要重写（返回低可信提示）
        if action == RevisionAction.NEED_REVISION:
            # 对于需要重写的情况，返回一个明显的低可信提示
            # 实际生产环境中可能需要调用 LLM 重新生成
            issues_text = "\n".join([f"- {issue}" for issue in check_result.issues_summary])
            
            revision_notice = f"""
⚠️ **回答需要修订**

系统检测到以下问题，当前回答可能存在风险：
{issues_text}

**处理方式：**
以下内容已降低置信度展示，**请谨慎参考**。
建议：
1. 补充相关资料后重新提问
2. 或针对具体问题提供更明确的上下文

---

"""
            modified_answer = revision_notice + modified_answer
            warning_added = "需要重写提示"
            confidence_downgraded = True
        
        return DowngradeResult(
            success=True,
            action=action,
            original_answer=original_answer,
            modified_answer=modified_answer,
            warning_added=warning_added,
            confidence_downgraded=confidence_downgraded,
            unknown_declared=unknown_declared,
        )
    
    def _prepend_warning(self, answer: str, warning: str) -> str:
        """
        在回答开头添加警告
        
        智能处理：
        - 如果回答开头已经有类似警告，不重复添加
        - 保持 Markdown 结构的完整性
        """
        # 检查是否已包含警告
        warning_keywords = ["⚠️", "低置信度", "资料健康度", "资料不足", "warning"]
        first_lines = answer[:500].lower()
        
        for keyword in warning_keywords:
            if keyword.lower() in first_lines:
                logger.debug("回答已包含警告，跳过重复添加")
                return answer
        
        # 在回答开头添加警告
        return warning.strip() + "\n\n" + answer
    
    def process_answer(
        self,
        answer_content: str,
        citations: List[Citation],
        material_health_score: Optional[int] = None,
        original_confidence: str = "high",
    ) -> Tuple[GuardrailCheckResult, DowngradeResult]:
        """
        完整处理流程：检查 + 应用动作
        
        参数：
        - answer_content: AI 回答内容
        - citations: 引用列表
        - material_health_score: 资料健康度评分
        - original_confidence: 原始置信度
        
        返回：
        - (检查结果, 处理结果)
        """
        # 1. 执行 Guardrail 检查
        check_result = self.checker.check(
            answer_content=answer_content,
            citations=citations,
            material_health_score=material_health_score,
            original_confidence=original_confidence,
        )
        
        # 2. 决定动作
        action, action_reason = self.determine_action(check_result)
        logger.info(f"决定动作: {action.value} - {action_reason}")
        
        # 3. 应用动作
        downgrade_result = self.apply_action(
            original_answer=answer_content,
            action=action,
            check_result=check_result,
        )
        
        return check_result, downgrade_result


# ========================================
# 便捷函数
# ========================================

_guardrail_checker_instance: Optional[GuardrailChecker] = None
_answer_rewriter_instance: Optional[AnswerRewriter] = None


def get_guardrail_checker() -> GuardrailChecker:
    """
    获取 Guardrail Checker 单例
    """
    global _guardrail_checker_instance
    if _guardrail_checker_instance is None:
        _guardrail_checker_instance = GuardrailChecker()
    return _guardrail_checker_instance


def get_answer_rewriter() -> AnswerRewriter:
    """
    获取 Answer Rewriter 单例
    """
    global _answer_rewriter_instance
    if _answer_rewriter_instance is None:
        checker = get_guardrail_checker()
        _answer_rewriter_instance = AnswerRewriter(checker=checker)
    return _answer_rewriter_instance


def reset_guardrail_services():
    """
    重置 Guardrail 服务实例（用于测试）
    """
    global _guardrail_checker_instance, _answer_rewriter_instance
    _guardrail_checker_instance = None
    _answer_rewriter_instance = None
