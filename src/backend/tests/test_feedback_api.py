# ========================================
# Project Insight Copilot v0.2
# Feedback API 集成测试
# ========================================
# 测试用户反馈 API 端点
# ========================================

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.database import get_db
from app.models.chat_message import ChatMessage
from app.models.feedback import Feedback


# ========================================
# 测试配置
# ========================================
TEST_MESSAGE_ID = "test-message-001"
TEST_USER_MESSAGE_ID = "test-message-user-001"
TEST_FEEDBACK_ID = "test-feedback-001"


# ========================================
# 辅助函数：创建模拟对象
# ========================================
def create_mock_chat_message(
    message_id: str = TEST_MESSAGE_ID,
    role: str = "assistant",
) -> ChatMessage:
    """
    创建模拟的 ChatMessage 对象
    """
    message = MagicMock(spec=ChatMessage)
    message.id = message_id
    message.session_id = "test-session-001"
    message.project_id = "test-project-001"
    message.role = role
    message.content = "测试回答内容"
    message.created_at = None
    return message


def create_mock_feedback(
    feedback_id: str = TEST_FEEDBACK_ID,
    message_id: str = TEST_MESSAGE_ID,
    helpful: bool = True,
) -> Feedback:
    """
    创建模拟的 Feedback 对象
    """
    feedback = MagicMock(spec=Feedback)
    feedback.id = feedback_id
    feedback.message_id = message_id
    feedback.helpful = helpful
    feedback.accuracy_score = 5
    feedback.citation_score = 4
    feedback.hallucination_flag = "no"
    feedback.comment = "测试反馈"
    feedback.created_at = None
    return feedback


# ========================================
# 测试：提交反馈 - 成功场景
# ========================================
@pytest.mark.asyncio
async def test_submit_feedback_success():
    """
    测试成功提交用户反馈
    """
    mock_message = create_mock_chat_message()
    mock_db = MagicMock()

    call_count = 0

    async def mock_execute(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        mock_result = MagicMock()
        if call_count == 1:
            mock_result.scalar_one_or_none.return_value = mock_message
        else:
            mock_result.scalar_one_or_none.return_value = None
        return mock_result

    mock_db.execute = AsyncMock(side_effect=mock_execute)
    mock_db.commit = AsyncMock()

    async def mock_refresh(feedback):
        feedback.id = TEST_FEEDBACK_ID
        feedback.created_at = datetime.now()
    mock_db.refresh = AsyncMock(side_effect=mock_refresh)
    mock_db.add = MagicMock()

    async def override_get_db():
        yield mock_db

    original_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_get_db

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver"
        ) as client:
            feedback_data = {
                "helpful": True,
                "accuracy_score": 5,
                "citation_score": 4,
                "hallucination_flag": "no",
                "comment": "回答很准确，非常有帮助！"
            }

            response = await client.post(
                f"/api/messages/{TEST_MESSAGE_ID}/feedback",
                json=feedback_data
            )

            assert response.status_code == 201
            data = response.json()
            assert "id" in data
            assert data["message_id"] == TEST_MESSAGE_ID
            assert data["helpful"] is True
            assert data["accuracy_score"] == 5
            assert data["citation_score"] == 4
            assert data["hallucination_flag"] == "no"
            assert data["comment"] == "回答很准确，非常有帮助！"
    finally:
        app.dependency_overrides = original_overrides


# ========================================
# 测试：提交反馈 - 最小字段（只有 helpful）
# ========================================
@pytest.mark.asyncio
async def test_submit_feedback_minimal_fields():
    """
    测试只提交必填字段（helpful）的反馈
    """
    mock_message = create_mock_chat_message()
    mock_db = MagicMock()

    call_count = 0

    async def mock_execute(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        mock_result = MagicMock()
        if call_count == 1:
            mock_result.scalar_one_or_none.return_value = mock_message
        else:
            mock_result.scalar_one_or_none.return_value = None
        return mock_result

    mock_db.execute = AsyncMock(side_effect=mock_execute)
    mock_db.commit = AsyncMock()

    async def mock_refresh(feedback):
        feedback.id = TEST_FEEDBACK_ID
        feedback.created_at = datetime.now()
    mock_db.refresh = AsyncMock(side_effect=mock_refresh)
    mock_db.add = MagicMock()

    async def override_get_db():
        yield mock_db

    original_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_get_db

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver"
        ) as client:
            feedback_data = {
                "helpful": False
            }

            response = await client.post(
                f"/api/messages/{TEST_MESSAGE_ID}/feedback",
                json=feedback_data
            )

            assert response.status_code == 201
            data = response.json()
            assert data["helpful"] is False
            assert data["accuracy_score"] is None
            assert data["citation_score"] is None
            assert data["hallucination_flag"] is None
            assert data["comment"] is None
    finally:
        app.dependency_overrides = original_overrides


# ========================================
# 测试：提交反馈 - 消息不存在
# ========================================
@pytest.mark.asyncio
async def test_submit_feedback_message_not_found():
    """
    测试对不存在的消息提交反馈，应返回 404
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
            feedback_data = {
                "helpful": True
            }

            response = await client.post(
                f"/api/messages/{TEST_MESSAGE_ID}/feedback",
                json=feedback_data
            )

            assert response.status_code == 404
            data = response.json()
            assert "detail" in data
            assert "消息不存在" in data["detail"]
    finally:
        app.dependency_overrides = original_overrides


# ========================================
# 测试：提交反馈 - 对用户消息提交反馈
# ========================================
@pytest.mark.asyncio
async def test_submit_feedback_user_message():
    """
    测试对用户消息（user 角色）提交反馈，应返回 400
    """
    mock_user_message = create_mock_chat_message(
        message_id=TEST_USER_MESSAGE_ID,
        role="user"
    )
    mock_db = MagicMock()

    call_count = 0

    async def mock_execute(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        mock_result = MagicMock()
        if call_count == 1:
            mock_result.scalar_one_or_none.return_value = mock_user_message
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
            feedback_data = {
                "helpful": True
            }

            response = await client.post(
                f"/api/messages/{TEST_USER_MESSAGE_ID}/feedback",
                json=feedback_data
            )

            assert response.status_code == 400
            data = response.json()
            assert "detail" in data
            assert "只能对 AI 回答" in data["detail"]
    finally:
        app.dependency_overrides = original_overrides


# ========================================
# 测试：提交反馈 - 重复提交
# ========================================
@pytest.mark.asyncio
async def test_submit_feedback_duplicate():
    """
    测试对同一条消息重复提交反馈，应返回 400
    """
    mock_message = create_mock_chat_message()
    mock_existing_feedback = create_mock_feedback()
    mock_db = MagicMock()

    call_count = 0

    async def mock_execute(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        mock_result = MagicMock()
        if call_count == 1:
            mock_result.scalar_one_or_none.return_value = mock_message
        else:
            mock_result.scalar_one_or_none.return_value = mock_existing_feedback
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
            feedback_data = {
                "helpful": True
            }

            response = await client.post(
                f"/api/messages/{TEST_MESSAGE_ID}/feedback",
                json=feedback_data
            )

            assert response.status_code == 400
            data = response.json()
            assert "detail" in data
            assert "已有反馈" in data["detail"]
    finally:
        app.dependency_overrides = original_overrides


# ========================================
# 测试：提交反馈 - 缺少必填字段
# ========================================
@pytest.mark.asyncio
async def test_submit_feedback_missing_helpful():
    """
    测试提交反馈时缺少必填字段 helpful，应返回 422
    """
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver"
    ) as client:
        feedback_data = {
            "accuracy_score": 5
        }

        response = await client.post(
            f"/api/messages/{TEST_MESSAGE_ID}/feedback",
            json=feedback_data
        )

        assert response.status_code == 422


# ========================================
# 测试：提交反馈 - 评分超出范围
# ========================================
@pytest.mark.asyncio
async def test_submit_feedback_invalid_score():
    """
    测试提交反馈时评分超出 1-5 范围，应返回 422
    """
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver"
    ) as client:
        feedback_data = {
            "helpful": True,
            "accuracy_score": 6
        }

        response = await client.post(
            f"/api/messages/{TEST_MESSAGE_ID}/feedback",
            json=feedback_data
        )

        assert response.status_code == 422


# ========================================
# 测试：提交反馈 - 无效的 hallucination_flag
# ========================================
@pytest.mark.asyncio
async def test_submit_feedback_invalid_hallucination_flag():
    """
    测试提交反馈时使用无效的 hallucination_flag 值，应返回 422
    """
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver"
    ) as client:
        feedback_data = {
            "helpful": True,
            "hallucination_flag": "invalid_value"
        }

        response = await client.post(
            f"/api/messages/{TEST_MESSAGE_ID}/feedback",
            json=feedback_data
        )

        assert response.status_code == 422
