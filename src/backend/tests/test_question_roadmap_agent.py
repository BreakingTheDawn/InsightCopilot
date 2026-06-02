# ========================================
# Project Insight Copilot v0.2
# Question Roadmap Agent 测试
# ========================================
# 验证追问路线 Agent 对外输出的关键字段。
# ========================================

import json
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.services.question_roadmap_agent_service import (
    QuestionPriority,
    QuestionRoadmapAgentService,
    QuestionRoadmapResult,
    RoadmapPhaseResult,
    RoadmapQuestion,
)


# ========================================
# 测试配置
# ========================================
TEST_PROJECT_ID = "test-project-question-roadmap"


# ========================================
# 辅助函数
# ========================================
def create_mock_health_report(score: int) -> MagicMock:
    """
    创建模拟的资料健康度报告
    """
    report = MagicMock()
    report.health_score = score
    report.missing_materials = ["api_doc"]
    return report


def create_mock_llm_response() -> str:
    """
    创建最小可用的 LLM JSON 响应
    """
    return json.dumps({"phases": []}, ensure_ascii=False)


# ========================================
# 测试用例
# ========================================
class TestQuestionRoadmapAgentService:
    """
    测试 QuestionRoadmapAgentService 对外输出
    """

    def test_roadmap_result_to_dict_matches_frontend_contract(self):
        """
        验证追问路线序列化为前端公开展示契约
        """
        service = QuestionRoadmapAgentService(MagicMock(), TEST_PROJECT_ID)
        result = QuestionRoadmapResult(
            phases=[
                RoadmapPhaseResult(
                    phase_id="product_business",
                    phase_name="产品与业务逻辑",
                    phase_goal="理解业务流程",
                    recommended_questions=[
                        RoadmapQuestion(
                            question="核心业务规则是什么？",
                            reason="需要补齐业务规则。",
                            priority=QuestionPriority.HIGH,
                        ),
                        RoadmapQuestion(
                            question="有哪些辅助流程？",
                            reason="需要了解辅助流程。",
                            priority=QuestionPriority.LOW,
                        ),
                    ],
                    expected_outcome="掌握业务逻辑",
                ),
                RoadmapPhaseResult(
                    phase_id="risk_handover",
                    phase_name="风险与交接",
                    phase_goal="识别风险",
                    recommended_questions=[],
                    expected_outcome="形成风险清单",
                ),
            ],
            confidence_level="medium",
        )

        # 序列化边界必须改名字段、聚合阶段优先级并移除 Enum 对象。
        output_dict = service._roadmap_result_to_dict(result)

        datetime.fromisoformat(output_dict["generated_at"])
        assert output_dict["phases"][0] == {
            "phase": "product_business_logic",
            "phase_name": "产品与业务逻辑",
            "phase_goal": "理解业务流程",
            "questions": [
                {
                    "question": "核心业务规则是什么？",
                    "priority": "high",
                    "rationale": "需要补齐业务规则。",
                },
                {
                    "question": "有哪些辅助流程？",
                    "priority": "low",
                    "rationale": "需要了解辅助流程。",
                },
            ],
            "expected_output": "掌握业务逻辑",
            "priority": "high",
        }
        assert output_dict["phases"][1]["phase"] == "risk_handover"
        assert output_dict["phases"][1]["questions"] == []
        assert output_dict["phases"][1]["priority"] == "medium"
        assert type(output_dict["phases"][0]["questions"][0]["priority"]) is str
        assert output_dict["confidence_level"] == "medium"

    @pytest.mark.asyncio
    async def test_low_health_output_uses_frontend_health_warning_field(self):
        """
        低健康度输出使用前端消费的 health_warning 字段
        """
        service = QuestionRoadmapAgentService(MagicMock(), TEST_PROJECT_ID)
        service._health_report = create_mock_health_report(score=50)
        service._citations = [{"file_name": "README.md", "snippet": "project context"}]
        service._llm_service = MagicMock()
        service._llm_service.chat = AsyncMock(
            return_value=MagicMock(
                success=True,
                content=create_mock_llm_response(),
                total_tokens=12,
            )
        )

        # 先触发低健康度警告，再验证对外输出字段。
        result, _ = await service.generate_roadmap()
        output_dict = service._roadmap_result_to_dict(result)

        assert output_dict["health_warning"]
        assert "health_warning_message" not in output_dict
