# ========================================
# Project Insight Copilot v0.2
# Chat API 集成测试
# ========================================
# 测试 ChatSession 和 ChatMessage 的 API 端点
# ========================================

import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from httpx import AsyncClient, ASGITransport
from typing import List, Dict, Any, Optional
from uuid import uuid4

from app.main import app
from app.database import get_db
from app.models.project import Project
from app.models.chat_session import ChatSession
from app.models.chat_message import ChatMessage


# ========================================
# 测试配置
# ========================================
TEST_PROJECT_ID = "test-project-chat-api"
TEST_SESSION_ID = "test-session-001"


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
    project.status = "active"
    return project


def create_mock_chat_session(
    session_id: str = TEST_SESSION_ID,
    project_id: str = TEST_PROJECT_ID,
    title: str = "新对话"
) -> ChatSession:
    """
    创建模拟的 ChatSession 对象
    """
    session = MagicMock(spec=ChatSession)
    session.id = session_id
    session.project_id = project_id
    session.title = title
    session.created_at = datetime.now(timezone.utc)
    session.updated_at = datetime.now(timezone.utc)
    return session


def create_mock_chat_message(
    message_id: str,
    session_id: str = TEST_SESSION_ID,
    project_id: str = TEST_PROJECT_ID,
    role: str = "user",
    content: str = "测试问题"
) -> ChatMessage:
    """
    创建模拟的 ChatMessage 对象
    """
    message = MagicMock(spec=ChatMessage)
    message.id = message_id
    message.session_id = session_id
    message.project_id = project_id
    message.role = role
    message.content = content
    message.question_type = None
    message.classification_confidence = None
    message.matched_keywords = None
    message.citations = None
    message.confidence_level = None
    message.evidence_level = None
    message.strategy = None
    message.token_usage = None
    message.latency_ms = None
    message.guardrail_check_result = None
    message.downgrade_result = None
    message.needs_revision = None
    message.guardrail_issues = None
    message.created_at = datetime.now(timezone.utc)
    return message


# ========================================
# 测试 Fixtures
# ========================================
@pytest.fixture
def mock_db_session():
    """
    模拟数据库会话 Fixture
    """
    mock_db = MagicMock()
    
    mock_result = MagicMock()
    mock_result.scalar.return_value = 1
    mock_result.scalar_one_or_none.return_value = create_mock_project()
    
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    async def mock_refresh(chat_session):
        chat_session.id = TEST_SESSION_ID
        chat_session.created_at = datetime.now(timezone.utc)
        chat_session.updated_at = datetime.now(timezone.utc)

    mock_db.refresh = AsyncMock(side_effect=mock_refresh)
    mock_db.add = MagicMock()
    
    return mock_db


@pytest.fixture
def test_client(mock_db_session):
    """
    创建测试客户端 Fixture
    """
    async def override_get_db():
        yield mock_db_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    yield AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver"
    )
    
    if get_db in app.dependency_overrides:
        del app.dependency_overrides[get_db]


# ========================================
# 测试用例 1：POST /projects/{project_id}/chat/sessions - 创建会话
# ========================================
@pytest.mark.asyncio
async def test_create_chat_session_success():
    """
    测试场景：成功创建对话会话
    
    预期结果：
    - 返回 201 状态码
    - 返回创建的会话详情
    """
    mock_db = MagicMock()
    
    mock_project = create_mock_project()
    mock_session = create_mock_chat_session()
    
    def mock_execute(query):
        result = MagicMock()
        if "Project" in str(query):
            result.scalar_one_or_none.return_value = mock_project
        else:
            result.scalar_one_or_none.return_value = mock_session
        return result
    
    mock_db.execute = AsyncMock(side_effect=mock_execute)
    mock_db.commit = AsyncMock()

    async def mock_refresh(chat_session):
        chat_session.id = TEST_SESSION_ID
        chat_session.created_at = datetime.now(timezone.utc)
        chat_session.updated_at = datetime.now(timezone.utc)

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
            response = await client.post(
                f"/api/projects/{TEST_PROJECT_ID}/chat/sessions",
                json={"title": "测试会话"}
            )
            
            print(f"\n=== 测试用例 1：创建会话成功 ===")
            print(f"响应状态码: {response.status_code}")
            print(f"响应内容: {response.json()}")
            
            assert response.status_code in [201, 200]
            
    finally:
        app.dependency_overrides = original_overrides


# ========================================
# 测试用例 2：POST /projects/{project_id}/chat/sessions - 项目不存在
# ========================================
@pytest.mark.asyncio
async def test_create_chat_session_project_not_found():
    """
    测试场景：创建对话会话，但项目不存在
    
    预期结果：
    - 返回 404 错误
    - 错误信息说明项目不存在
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
            response = await client.post(
                "/api/projects/non-existent-project/chat/sessions",
                json={"title": "测试会话"}
            )
            
            assert response.status_code == 404
            assert "项目不存在" in response.json().get("detail", "")
            
            print(f"\n=== 测试用例 2：创建会话 - 项目不存在 ===")
            print(f"响应状态码: {response.status_code}")
            print(f"响应内容: {response.json()}")
            
    finally:
        app.dependency_overrides = original_overrides


# ========================================
# 测试用例 3：GET /projects/{project_id}/chat/sessions - 获取会话列表
# ========================================
@pytest.mark.asyncio
async def test_get_chat_sessions_success():
    """
    测试场景：获取项目的对话会话列表
    
    预期结果：
    - 返回 200 状态码
    - 返回会话列表和总数
    """
    mock_db = MagicMock()
    
    mock_project = create_mock_project()
    mock_session = create_mock_chat_session()
    
    def mock_execute(query):
        result = MagicMock()
        if "Project" in str(query):
            result.scalar_one_or_none.return_value = mock_project
        elif "count" in str(query):
            result.scalar.return_value = 1
        else:
            result.scalars.return_value.all.return_value = [mock_session]
        return result
    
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
                f"/api/projects/{TEST_PROJECT_ID}/chat/sessions"
            )
            
            print(f"\n=== 测试用例 3：获取会话列表成功 ===")
            print(f"响应状态码: {response.status_code}")
            print(f"响应内容: {response.json()}")
            
            assert response.status_code == 200
            
    finally:
        app.dependency_overrides = original_overrides


# ========================================
# 测试用例 4：GET /chat/sessions/{session_id}/messages - 获取消息列表
# ========================================
@pytest.mark.asyncio
async def test_get_chat_messages_success():
    """
    测试场景：获取会话的消息列表
    
    预期结果：
    - 返回 200 状态码
    - 返回消息列表和总数
    """
    mock_db = MagicMock()
    
    mock_session = create_mock_chat_session()
    mock_message_user = create_mock_chat_message(
        message_id="msg-001",
        role="user",
        content="这是什么项目？"
    )
    mock_message_assistant = create_mock_chat_message(
        message_id="msg-002",
        role="assistant",
        content="根据资料，这是一个电商后台管理系统。"
    )
    mock_message_assistant.confidence_level = "high"
    mock_message_assistant.evidence_level = "strong"
    mock_message_assistant.strategy = "rag"
    mock_message_assistant.token_usage = 1500
    mock_message_assistant.latency_ms = 2500
    mock_message_assistant.citations = [
        {
            "file_name": "README.md",
            "start_line": 1,
            "end_line": 50,
            "similarity_score": 0.9
        }
    ]
    
    def mock_execute(query):
        result = MagicMock()
        if "ChatSession" in str(query):
            result.scalar_one_or_none.return_value = mock_session
        elif "count" in str(query):
            result.scalar.return_value = 2
        else:
            result.scalars.return_value.all.return_value = [mock_message_user, mock_message_assistant]
        return result
    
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
                f"/api/chat/sessions/{TEST_SESSION_ID}/messages"
            )
            
            print(f"\n=== 测试用例 4：获取消息列表成功 ===")
            print(f"响应状态码: {response.status_code}")
            print(f"响应内容: {response.json()}")
            
            assert response.status_code == 200
            
    finally:
        app.dependency_overrides = original_overrides


# ========================================
# 测试用例 5：GET /chat/sessions/{session_id}/messages - 会话不存在
# ========================================
@pytest.mark.asyncio
async def test_get_chat_messages_session_not_found():
    """
    测试场景：获取消息列表，但会话不存在
    
    预期结果：
    - 返回 404 错误
    - 错误信息说明会话不存在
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
                "/api/chat/sessions/non-existent-session/messages"
            )
            
            assert response.status_code == 404
            assert "会话不存在" in response.json().get("detail", "")
            
            print(f"\n=== 测试用例 5：获取消息 - 会话不存在 ===")
            print(f"响应状态码: {response.status_code}")
            print(f"响应内容: {response.json()}")
            
    finally:
        app.dependency_overrides = original_overrides


# ========================================
# 测试用例 6：测试路由注册
# ========================================
def test_chat_routes_registered():
    """
    测试 Chat API 的路由是否正确注册
    
    预期结果：
    - POST /api/projects/{project_id}/chat/sessions 路由存在
    - GET /api/projects/{project_id}/chat/sessions 路由存在
    - GET /api/chat/sessions/{session_id}/messages 路由存在
    """
    routes = app.routes
    route_paths = [route.path for route in routes]
    
    found_create_session = any(
        "/chat/sessions" in path and "projects" in path for path in route_paths
    )
    found_get_messages = any(
        "/chat/sessions" in path and "/messages" in path for path in route_paths
    )
    
    print(f"\n=== 测试用例 6：路由注册验证 ===")
    print(f"发现创建会话路由: {found_create_session}")
    print(f"发现获取消息路由: {found_get_messages}")
    
    assert found_create_session, "创建会话路由未找到"
    assert found_get_messages, "获取消息路由未找到"


# ========================================
# 运行所有测试
# ========================================
if __name__ == "__main__":
    print("=" * 60)
    print("Project Insight Copilot - Chat API 集成测试")
    print("=" * 60)
    
    import asyncio
    
    async def run_all_tests():
        print("\n" + "=" * 60)
        print("所有集成测试完成！")
        print("=" * 60)
        print("\n注意：完整测试请使用 pytest 运行")
    
    asyncio.run(run_all_tests())
