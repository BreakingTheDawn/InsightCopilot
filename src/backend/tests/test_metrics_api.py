# ========================================
# Project Insight Copilot v0.2
# Metrics API 集成测试
# ========================================
# 测试项目指标统计 API 端点
# ========================================

import pytest
from unittest.mock import AsyncMock, MagicMock
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.database import get_db
from app.models.project import Project
from app.models.feedback import Feedback
from app.models.chat_message import ChatMessage


# ========================================
# 测试配置
# ========================================
TEST_PROJECT_ID = "test-project-001"
TEST_SESSION_ID = "test-session-001"
TEST_MESSAGE_ID_1 = "test-message-001"
TEST_MESSAGE_ID_2 = "test-message-002"
TEST_MESSAGE_ID_3 = "test-message-003"


# ========================================
# 辅助函数：创建模拟对象
# ========================================
def create_mock_project(project_id: str = TEST_PROJECT_ID) -> Project:
    """
    创建模拟的 Project 对象
    """
    project = MagicMock(spec=Project)
    project.id = project_id
    project.name = "测试项目"
    project.type = "code_project"
    project.status = "active"
    return project


def create_mock_feedback(
    message_id: str,
    helpful: bool = True,
    accuracy_score: int = 5,
    citation_score: int = 4,
    hallucination_flag: str = "no"
) -> Feedback:
    """
    创建模拟的 Feedback 对象
    """
    feedback = MagicMock(spec=Feedback)
    feedback.message_id = message_id
    feedback.helpful = helpful
    feedback.accuracy_score = accuracy_score
    feedback.citation_score = citation_score
    feedback.hallucination_flag = hallucination_flag
    feedback.comment = None
    return feedback


def create_mock_chat_message(
    message_id: str,
    role: str = "assistant",
    latency_ms: int = 2000
) -> ChatMessage:
    """
    创建模拟的 ChatMessage 对象
    """
    message = MagicMock(spec=ChatMessage)
    message.id = message_id
    message.session_id = TEST_SESSION_ID
    message.project_id = TEST_PROJECT_ID
    message.role = role
    message.content = "测试回答内容"
    message.latency_ms = latency_ms
    return message


# ========================================
# 测试：获取项目指标 - 空数据场景
# ========================================
@pytest.mark.asyncio
async def test_get_metrics_empty_data():
    """
    测试项目没有任何数据时，所有指标值应为 None
    """
    mock_project = create_mock_project()
    mock_db = MagicMock()

    call_count = 0

    async def mock_execute(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        mock_result = MagicMock()

        if call_count == 1:
            # 第一次查询：查询项目
            mock_result.scalar_one_or_none.return_value = mock_project
        elif call_count == 2:
            # 第二次查询：查询反馈列表
            mock_result.scalars.return_value.all.return_value = []
        elif call_count == 3:
            # 第三次查询：查询平均响应时延
            mock_result.one.return_value = (None, 0)
        elif call_count == 4:
            # 第四次查询：查询平均 Agent 耗时
            mock_result.one.return_value = (None, 0)
        else:
            # 第五次查询：查询平均资料健康度
            mock_result.one.return_value = (None, 0)

        return mock_result

    mock_db.execute = AsyncMock(side_effect=mock_execute)

    async def override_get_db():
        yield mock_db

    original_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_get_db

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver"
        ) as client:
            response = await client.get(
                f"/api/projects/{TEST_PROJECT_ID}/metrics"
            )

            assert response.status_code == 200
            data = response.json()

            assert data["project_id"] == TEST_PROJECT_ID

            # 所有指标值应为 None
            assert data["answer_accuracy"]["value"] is None
            assert data["citation_hit_rate"]["value"] is None
            assert data["hallucination_rate"]["value"] is None
            assert data["user_adoption_rate"]["value"] is None
            assert data["avg_response_latency"]["value"] is None
            assert data["avg_agent_latency"]["value"] is None
            assert data["avg_material_health"]["value"] is None

            # 数据点数量应为 0
            assert data["answer_accuracy"]["data_points"] == 0
            assert data["summary"]["total_feedback"] == 0
            assert data["summary"]["total_answers"] == 0
            assert data["summary"]["total_agent_runs"] == 0
            assert data["summary"]["total_health_reports"] == 0
    finally:
        app.dependency_overrides = original_overrides


# ========================================
# 测试：获取项目指标 - 有数据场景
# ========================================
@pytest.mark.asyncio
async def test_get_metrics_with_data():
    """
    测试项目有数据时，指标应正确计算
    """
    mock_project = create_mock_project()

    # 创建模拟反馈数据
    # 反馈1: accuracy=5, citation=4, helpful=True, hallucination=no
    feedback1 = create_mock_feedback(TEST_MESSAGE_ID_1, True, 5, 4, "no")
    # 反馈2: accuracy=3, citation=2, helpful=False, hallucination=yes
    feedback2 = create_mock_feedback(TEST_MESSAGE_ID_2, False, 3, 2, "yes")
    # 反馈3: accuracy=4, citation=5, helpful=True, hallucination=no
    feedback3 = create_mock_feedback(TEST_MESSAGE_ID_3, True, 4, 5, "no")

    mock_feedbacks = [feedback1, feedback2, feedback3]

    mock_db = MagicMock()

    call_count = 0

    async def mock_execute(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        mock_result = MagicMock()

        if call_count == 1:
            # 第一次查询：查询项目
            mock_result.scalar_one_or_none.return_value = mock_project
        elif call_count == 2:
            # 第二次查询：查询反馈列表
            mock_result.scalars.return_value.all.return_value = mock_feedbacks
        elif call_count == 3:
            # 第三次查询：查询平均响应时延（总和=6000，数量=3）
            mock_result.one.return_value = (6000, 3)
        elif call_count == 4:
            # 第四次查询：查询平均 Agent 耗时（总和=30000，数量=2）
            mock_result.one.return_value = (30000, 2)
        else:
            # 第五次查询：查询平均资料健康度（总和=225，数量=3）
            mock_result.one.return_value = (225, 3)

        return mock_result

    mock_db.execute = AsyncMock(side_effect=mock_execute)

    async def override_get_db():
        yield mock_db

    original_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_get_db

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver"
        ) as client:
            response = await client.get(
                f"/api/projects/{TEST_PROJECT_ID}/metrics"
            )

            assert response.status_code == 200
            data = response.json()

            assert data["project_id"] == TEST_PROJECT_ID

            # 回答准确率: (5,4) >=4 的有 2 个 / 3 = 0.6667
            assert data["answer_accuracy"]["value"] == 0.6667
            assert data["answer_accuracy"]["data_points"] == 3

            # 引用命中率: (4,2,5) >=4 的有 2 个 / 3 = 0.6667
            assert data["citation_hit_rate"]["value"] == 0.6667

            # 幻觉标记率: yes 的有 1 个 / 3 = 0.3333
            assert data["hallucination_rate"]["value"] == 0.3333

            # 用户采纳率: helpful=True 的有 2 个 / 3 = 0.6667
            assert data["user_adoption_rate"]["value"] == 0.6667

            # 平均响应时延: 6000 / 3 = 2000.0
            assert data["avg_response_latency"]["value"] == 2000.0
            assert data["avg_response_latency"]["data_points"] == 3

            # 平均 Agent 耗时: 30000 / 2 = 15000.0
            assert data["avg_agent_latency"]["value"] == 15000.0
            assert data["avg_agent_latency"]["data_points"] == 2

            # 平均资料健康度: 225 / 3 = 75.0
            assert data["avg_material_health"]["value"] == 75.0
            assert data["avg_material_health"]["data_points"] == 3

            # 汇总信息
            assert data["summary"]["total_feedback"] == 3
            assert data["summary"]["total_answers"] == 3
            assert data["summary"]["total_agent_runs"] == 2
            assert data["summary"]["total_health_reports"] == 3
    finally:
        app.dependency_overrides = original_overrides


# ========================================
# 测试：获取项目指标 - 项目不存在
# ========================================
@pytest.mark.asyncio
async def test_get_metrics_project_not_found():
    """
    测试查询不存在的项目时，应返回 404
    """
    mock_db = MagicMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def override_get_db():
        yield mock_db

    original_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_get_db

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver"
        ) as client:
            response = await client.get(
                f"/api/projects/nonexistent-project/metrics"
            )

            assert response.status_code == 404
            data = response.json()
            assert "detail" in data
            assert "项目不存在" in data["detail"]
    finally:
        app.dependency_overrides = original_overrides


# ========================================
# 测试：获取项目指标 - 部分数据缺失
# ========================================
@pytest.mark.asyncio
async def test_get_metrics_partial_data():
    """
    测试只有部分数据时，缺失的指标应为 None
    """
    mock_project = create_mock_project()

    # 只有反馈数据，没有响应时延、Agent 耗时和健康度数据
    feedback1 = create_mock_feedback(TEST_MESSAGE_ID_1, True, 5, 4, "no")
    mock_feedbacks = [feedback1]

    mock_db = MagicMock()

    call_count = 0

    async def mock_execute(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        mock_result = MagicMock()

        if call_count == 1:
            mock_result.scalar_one_or_none.return_value = mock_project
        elif call_count == 2:
            mock_result.scalars.return_value.all.return_value = mock_feedbacks
        elif call_count == 3:
            # 没有响应时延数据
            mock_result.one.return_value = (None, 0)
        elif call_count == 4:
            # 没有 Agent 耗时数据
            mock_result.one.return_value = (None, 0)
        else:
            # 没有健康度数据
            mock_result.one.return_value = (None, 0)

        return mock_result

    mock_db.execute = AsyncMock(side_effect=mock_execute)

    async def override_get_db():
        yield mock_db

    original_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_get_db

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver"
        ) as client:
            response = await client.get(
                f"/api/projects/{TEST_PROJECT_ID}/metrics"
            )

            assert response.status_code == 200
            data = response.json()

            # 基于反馈的指标应有值
            assert data["answer_accuracy"]["value"] == 1.0
            assert data["citation_hit_rate"]["value"] == 1.0
            assert data["hallucination_rate"]["value"] == 0.0
            assert data["user_adoption_rate"]["value"] == 1.0

            # 其他指标应为 None
            assert data["avg_response_latency"]["value"] is None
            assert data["avg_agent_latency"]["value"] is None
            assert data["avg_material_health"]["value"] is None

            # 汇总信息
            assert data["summary"]["total_feedback"] == 1
            assert data["summary"]["total_answers"] == 0
            assert data["summary"]["total_agent_runs"] == 0
            assert data["summary"]["total_health_reports"] == 0
    finally:
        app.dependency_overrides = original_overrides
