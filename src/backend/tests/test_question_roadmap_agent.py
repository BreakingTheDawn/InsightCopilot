# ========================================
# Project Insight Copilot v0.2
# Question Roadmap Agent 测试
# ========================================
# 验证追问路线 Agent 对外输出的关键字段。
# ========================================

import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.services.question_roadmap_agent_service import QuestionRoadmapAgentService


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
