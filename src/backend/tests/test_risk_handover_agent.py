# ========================================
# Project Insight Copilot v0.2
# 风险与交接检查 Agent 单元测试
# ========================================
# 测试 RiskHandoverAgentService 的核心逻辑
# 包括：Guardrail 检查、数据结构转换、置信度计算等
# ========================================

import pytest
import json
from unittest.mock import MagicMock, AsyncMock, patch
from typing import Dict, Any

from app.services.risk_handover_agent_service import (
    RiskHandoverAgentService,
    RiskType,
    SeverityLevel,
    ProbabilityLevel,
    RiskEvidenceLevel,
    ChecklistItemStatus,
    RiskItem,
    VerificationQuestion,
    HandoverChecklistItem,
    RiskHandoverResult,
)


# ========================================
# 测试数据
# ========================================

def create_sample_risk(
    name: str = "测试风险",
    severity: SeverityLevel = SeverityLevel.HIGH,
    evidence_level: RiskEvidenceLevel = RiskEvidenceLevel.STRONG,
    has_evidence: bool = True
) -> RiskItem:
    """创建示例风险项"""
    return RiskItem(
        name=name,
        risk_type=RiskType.ARCHITECTURE,
        severity=severity,
        probability=ProbabilityLevel.MEDIUM,
        evidence_level=evidence_level,
        evidence_sources=["有证据支持"] if has_evidence else [],
        impact_scope="影响核心模块",
        verification_method="检查相关文档",
        suggestion="建议优化设计",
        citation_refs=[0],
        needs_verification=False
    )


def create_sample_result(risks: list = None) -> RiskHandoverResult:
    """创建示例风险分析结果"""
    result = RiskHandoverResult()
    result.risks = risks or []
    result.verification_questions = []
    result.handover_checklist = []
    result.missing_materials = []
    result.suggested_next_actions = []
    result.confidence_level = "medium"
    return result


# ========================================
# 测试用例：Guardrail 检查
# ========================================

class TestGuardrailChecks:
    """Guardrail 检查测试类"""
    
    def test_high_risk_with_strong_evidence_no_verification_needed(self):
        """
        测试场景：高风险 + 强证据 = 不需要验证
        预期结果：needs_verification 保持 False
        """
        service = RiskHandoverAgentService(MagicMock(), "test-project")
        risk = create_sample_risk(
            name="有强证据的高风险",
            severity=SeverityLevel.HIGH,
            evidence_level=RiskEvidenceLevel.STRONG,
            has_evidence=True
        )
        result = create_sample_result([risk])
        
        service._apply_guardrail_checks(result)
        
        assert risk.needs_verification == False, "有强证据的高风险不需要标记为待验证"
        assert len(result.verification_questions) == 0, "不应添加验证问题"
    
    def test_high_risk_with_weak_evidence_needs_verification(self):
        """
        测试场景：高风险 + 弱证据 = 需要验证
        预期结果：needs_verification = True，添加验证问题
        """
        service = RiskHandoverAgentService(MagicMock(), "test-project")
        risk = create_sample_risk(
            name="弱证据的高风险",
            severity=SeverityLevel.HIGH,
            evidence_level=RiskEvidenceLevel.WEAK,
            has_evidence=False
        )
        result = create_sample_result([risk])
        
        service._apply_guardrail_checks(result)
        
        assert risk.needs_verification == True, "弱证据的高风险应标记为待验证"
        assert len(result.verification_questions) == 1, "应添加一个验证问题"
        assert result.verification_questions[0].related_risk == risk.name
    
    def test_high_risk_with_speculation_downgraded(self):
        """
        测试场景：高风险 + 推测证据 = 降低严重程度并标记待验证
        预期结果：severity 降为 medium，needs_verification = True
        """
        service = RiskHandoverAgentService(MagicMock(), "test-project")
        risk = create_sample_risk(
            name="推测的高风险",
            severity=SeverityLevel.HIGH,
            evidence_level=RiskEvidenceLevel.SPECULATION,
            has_evidence=False
        )
        result = create_sample_result([risk])
        
        service._apply_guardrail_checks(result)
        
        assert risk.severity == SeverityLevel.MEDIUM, "推测的高风险应降级为中风险"
        assert risk.needs_verification == True, "推测的高风险应标记为待验证"
    
    def test_medium_risk_no_guardrail_action(self):
        """
        测试场景：中风险 + 任何证据等级 = 不触发 Guardrail
        预期结果：保持原样
        """
        service = RiskHandoverAgentService(MagicMock(), "test-project")
        risk = create_sample_risk(
            name="中风险",
            severity=SeverityLevel.MEDIUM,
            evidence_level=RiskEvidenceLevel.SPECULATION,
            has_evidence=False
        )
        original_severity = risk.severity
        result = create_sample_result([risk])
        
        service._apply_guardrail_checks(result)
        
        assert risk.severity == original_severity, "中风险不应被降级"
        assert risk.needs_verification == False, "中风险默认不需要验证"
    
    def test_multiple_risks_mixed_evidence(self):
        """
        测试场景：多个风险，混合证据等级
        预期结果：只有高风险且无强证据的被标记
        """
        service = RiskHandoverAgentService(MagicMock(), "test-project")
        
        risks = [
            create_sample_risk("高风险+强证据", SeverityLevel.HIGH, RiskEvidenceLevel.STRONG, True),
            create_sample_risk("高风险+弱证据", SeverityLevel.HIGH, RiskEvidenceLevel.WEAK, False),
            create_sample_risk("中风险+推测", SeverityLevel.MEDIUM, RiskEvidenceLevel.SPECULATION, False),
            create_sample_risk("高风险+推测", SeverityLevel.HIGH, RiskEvidenceLevel.SPECULATION, False),
        ]
        result = create_sample_result(risks)
        
        service._apply_guardrail_checks(result)
        
        assert risks[0].needs_verification == False
        assert risks[1].needs_verification == True
        assert risks[2].needs_verification == False
        assert risks[3].needs_verification == True
        assert risks[3].severity == SeverityLevel.MEDIUM  # 被降级
        assert len(result.verification_questions) == 2  # 两个高风险需要验证


# ========================================
# 测试用例：置信度计算
# ========================================

class TestConfidenceCalculation:
    """置信度计算测试类"""
    
    def test_determine_confidence_high_chunk_count(self):
        """
        测试场景：检索到大量片段（>=10）
        预期结果：base_confidence = high
        """
        service = RiskHandoverAgentService(MagicMock(), "test-project")
        service._health_report = None
        
        confidence = service._determine_confidence(15)
        assert confidence == "high"
    
    def test_determine_confidence_medium_chunk_count(self):
        """
        测试场景：检索到中等数量片段（5-9）
        预期结果：base_confidence = medium
        """
        service = RiskHandoverAgentService(MagicMock(), "test-project")
        service._health_report = None
        
        confidence = service._determine_confidence(7)
        assert confidence == "medium"
    
    def test_determine_confidence_low_chunk_count(self):
        """
        测试场景：检索到少量片段（<5）
        预期结果：base_confidence = low
        """
        service = RiskHandoverAgentService(MagicMock(), "test-project")
        service._health_report = None
        
        confidence = service._determine_confidence(3)
        assert confidence == "low"
    
    def test_determine_confidence_zero_chunks(self):
        """
        测试场景：没有检索到片段
        预期结果：base_confidence = low
        """
        service = RiskHandoverAgentService(MagicMock(), "test-project")
        service._health_report = None
        
        confidence = service._determine_confidence(0)
        assert confidence == "low"
    
    def test_determine_confidence_with_low_health_score(self):
        """
        测试场景：资料健康度低，应降低置信度
        预期结果：high -> medium，medium -> low
        """
        service = RiskHandoverAgentService(MagicMock(), "test-project")
        
        # 模拟健康度报告
        mock_health_report = MagicMock()
        mock_health_report.health_score = 35  # 低于 40
        service._health_report = mock_health_report
        
        # 即使片段数多，健康度低也应返回 low
        confidence = service._determine_confidence(15)
        assert confidence == "low"
    
    def test_determine_confidence_with_medium_health_score(self):
        """
        测试场景：资料健康度中等（40-60），high 应降为 medium
        预期结果：high -> medium
        """
        service = RiskHandoverAgentService(MagicMock(), "test-project")
        
        mock_health_report = MagicMock()
        mock_health_report.health_score = 50  # 40-60 之间
        service._health_report = mock_health_report
        
        # 高置信度应降为中
        confidence = service._determine_confidence(15)  # 本来应该是 high
        assert confidence == "medium"


# ========================================
# 测试用例：JSON 解析和数据转换
# ========================================

class TestJsonParsing:
    """JSON 解析测试类"""
    
    def test_extract_json_pure_json(self):
        """
        测试场景：纯 JSON 字符串
        预期结果：正确提取
        """
        service = RiskHandoverAgentService(MagicMock(), "test-project")
        content = '{"key": "value"}'
        
        result = service._extract_json(content)
        assert result == '{"key": "value"}'
    
    def test_extract_json_with_code_block(self):
        """
        测试场景：被 ```json 包裹的 JSON
        预期结果：正确提取
        """
        service = RiskHandoverAgentService(MagicMock(), "test-project")
        content = '''```json
{"key": "value"}
```'''
        
        result = service._extract_json(content)
        assert result == '{"key": "value"}'
    
    def test_extract_json_with_generic_code_block(self):
        """
        测试场景：被 ``` 包裹的 JSON（无语言标识）
        预期结果：正确提取
        """
        service = RiskHandoverAgentService(MagicMock(), "test-project")
        content = '''```
{"key": "value"}
```'''
        
        result = service._extract_json(content)
        assert result == '{"key": "value"}'
    
    def test_extract_json_with_surrounding_text(self):
        """
        测试场景：JSON 被其他文本包裹
        预期结果：正确提取 JSON 部分
        """
        service = RiskHandoverAgentService(MagicMock(), "test-project")
        content = '''这是一些前置文本
{"key": "value", "nested": {"data": 123}}
这是一些后置文本'''
        
        result = service._extract_json(content)
        assert result == '{"key": "value", "nested": {"data": 123}}'
    
    def test_build_result_from_json_complete(self):
        """
        测试场景：完整的 JSON 数据
        预期结果：正确构建 RiskHandoverResult
        """
        service = RiskHandoverAgentService(MagicMock(), "test-project")
        
        json_data = {
            "risks": [
                {
                    "name": "测试风险1",
                    "risk_type": "architecture",
                    "severity": "high",
                    "probability": "medium",
                    "evidence_level": "strong",
                    "evidence_sources": ["文档片段1"],
                    "impact_scope": "核心模块",
                    "verification_method": "检查文档",
                    "suggestion": "优化设计",
                    "citation_refs": [0],
                    "needs_verification": False
                }
            ],
            "verification_questions": [
                {
                    "question": "验证问题1",
                    "reason": "需要确认",
                    "priority": "high",
                    "related_risk": "测试风险1",
                    "citation_refs": [0]
                }
            ],
            "handover_checklist": [
                {
                    "item_name": "检查项1",
                    "description": "说明1",
                    "category": "文档",
                    "status": "pending",
                    "verification_method": "查阅文档",
                    "citation_refs": []
                }
            ],
            "missing_materials": ["缺失文档1"],
            "suggested_next_actions": ["行动1"]
        }
        
        result = service._build_result_from_json(json_data)
        
        assert len(result.risks) == 1
        assert result.risks[0].name == "测试风险1"
        assert result.risks[0].risk_type == RiskType.ARCHITECTURE
        assert result.risks[0].severity == SeverityLevel.HIGH
        
        assert len(result.verification_questions) == 1
        assert result.verification_questions[0].question == "验证问题1"
        
        assert len(result.handover_checklist) == 1
        assert result.handover_checklist[0].item_name == "检查项1"
        
        assert result.missing_materials == ["缺失文档1"]
        assert result.suggested_next_actions == ["行动1"]
    
    def test_build_result_from_json_invalid_fields_ignored(self):
        """
        测试场景：包含无效字段的 JSON
        预期结果：忽略无效字段，使用默认值
        """
        service = RiskHandoverAgentService(MagicMock(), "test-project")
        
        json_data = {
            "risks": [
                {
                    "name": "测试风险",
                    "risk_type": "invalid_type",  # 无效类型
                    "severity": "invalid_severity",  # 无效严重程度
                },
                "not a dict",  # 非字典项应被忽略
            ],
            "verification_questions": [
                "not a dict"  # 非字典项应被忽略
            ]
        }
        
        result = service._build_result_from_json(json_data)
        
        assert len(result.risks) == 1  # 只有第一个有效
        assert result.risks[0].risk_type == RiskType.OTHER  # 默认值
        assert result.risks[0].severity == SeverityLevel.LOW  # 默认值
        assert len(result.verification_questions) == 0  # 没有有效项

    def test_build_result_from_json_normalizes_invalid_llm_enums(self):
        """
        测试场景：LLM JSON 包含非法枚举值
        预期结果：所有枚举字段归一化为安全默认值
        """
        service = RiskHandoverAgentService(MagicMock(), "test-project")

        json_data = {
            "risks": [
                {
                    "name": "枚举值异常",
                    "risk_type": "critical",
                    "severity": "urgent",
                    "probability": "certain",
                    "evidence_level": "confirmed",
                }
            ],
            "handover_checklist": [
                {
                    "item_name": "检查异常状态",
                    "description": "LLM 返回了未定义状态",
                    "category": "其他",
                    "status": "done",
                }
            ],
        }

        result = service._build_result_from_json(json_data)

        assert result.risks[0].risk_type == RiskType.OTHER
        assert result.risks[0].severity == SeverityLevel.LOW
        assert result.risks[0].probability == ProbabilityLevel.LOW
        assert result.risks[0].evidence_level == RiskEvidenceLevel.SPECULATION
        assert result.handover_checklist[0].status == ChecklistItemStatus.PENDING

    def test_build_result_from_json_string_materials(self):
        """
        测试场景：missing_materials 是字符串而不是数组
        预期结果：自动转换为数组
        """
        service = RiskHandoverAgentService(MagicMock(), "test-project")
        
        json_data = {
            "missing_materials": "单个缺失资料",
            "suggested_next_actions": "单个建议"
        }
        
        result = service._build_result_from_json(json_data)
        
        assert result.missing_materials == ["单个缺失资料"]
        assert result.suggested_next_actions == ["单个建议"]


# ========================================
# 测试用例：数据类结构
# ========================================

class TestDataClasses:
    """数据类测试类"""
    
    def test_risk_item_defaults(self):
        """测试 RiskItem 默认值"""
        risk = RiskItem(
            name="测试",
            risk_type=RiskType.OTHER,
            severity=SeverityLevel.LOW,
            probability=ProbabilityLevel.LOW,
            evidence_level=RiskEvidenceLevel.SPECULATION,
            evidence_sources=[],
            impact_scope="",
            verification_method="",
            suggestion="",
            citation_refs=[],
            needs_verification=False
        )
        
        assert risk.name == "测试"
        assert risk.needs_verification == False
    
    def test_risk_handover_result_defaults(self):
        """测试 RiskHandoverResult 默认值"""
        result = RiskHandoverResult()
        
        assert result.risks == []
        assert result.verification_questions == []
        assert result.handover_checklist == []
        assert result.missing_materials == []
        assert result.suggested_next_actions == []
        assert result.confidence_level == "medium"
        assert result.material_health_score is None
        assert result.has_health_warning == False


# ========================================
# 测试用例：上下文构建
# ========================================

class TestContextBuilding:
    """上下文构建测试类"""
    
    def test_build_context_section_empty(self):
        """测试场景：没有 citations"""
        service = RiskHandoverAgentService(MagicMock(), "test-project")
        service._citations = []
        
        context = service._build_context_section()
        assert "[没有找到相关参考资料]" in context
    
    def test_build_context_section_with_citations(self):
        """测试场景：有 citations"""
        service = RiskHandoverAgentService(MagicMock(), "test-project")
        service._citations = [
            {
                "file_name": "test.md",
                "start_line": 10,
                "end_line": 20,
                "section_title": "测试章节",
                "similarity_score": 0.85,
                "content": "这是测试内容"
            }
        ]
        
        context = service._build_context_section()
        assert "[1]" in context
        assert "test.md" in context
        assert "行: 10-20" in context
        assert "测试章节" in context
        assert "这是测试内容" in context


# ========================================
# 运行测试
# ========================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
