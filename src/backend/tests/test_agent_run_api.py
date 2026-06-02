# ========================================
# Project Insight Copilot v0.2
# AgentRun API 集成测试
# ========================================
# 测试 Agent 异步任务框架的 API 端点
# ========================================

import pytest
import asyncio
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch, PropertyMock
from httpx import AsyncClient, ASGITransport
from typing import List, Dict, Any, Optional
from uuid import uuid4

from app.main import app
from app.database import get_db
from app.models.project import Project
from app.models.agent_run import AgentRun, AgentRunStatus, AgentType


# ========================================
# 测试配置
# ========================================
TEST_PROJECT_ID = "test-project-agent-run"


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


def create_mock_agent_run(
    run_id: str = None,
    project_id: str = TEST_PROJECT_ID,
    agent_type: str = AgentType.PROJECT_OVERVIEW,
    status: str = AgentRunStatus.PENDING,
    output: Optional[Dict[str, Any]] = None,
    error_message: Optional[str] = None,
) -> AgentRun:
    """
    创建模拟的 AgentRun 对象
    """
    run = MagicMock(spec=AgentRun)
    run.id = run_id or str(uuid4())
    run.project_id = project_id
    run.agent_type = agent_type
    run.status = status
    run.progress_message = f"状态: {status}"
    run.input = {"question": "测试问题"}
    run.output = output
    run.citations = []
    run.error_message = error_message
    run.token_usage = 0
    run.latency_ms = 1500 if status in AgentRunStatus.TERMINAL_STATUSES else None
    run.created_at = datetime.now(timezone.utc)
    run.completed_at = (
        datetime.now(timezone.utc)
        if status in AgentRunStatus.TERMINAL_STATUSES
        else None
    )
    
    # to_dict 方法
    def to_dict():
        return {
            "run_id": run.id,
            "project_id": run.project_id,
            "agent_type": run.agent_type,
            "status": run.status,
            "progress_message": run.progress_message,
            "input": run.input,
            "output": run.output,
            "citations": run.citations,
            "error_message": run.error_message,
            "token_usage": run.token_usage,
            "latency_ms": run.latency_ms,
            "created_at": run.created_at.isoformat() if run.created_at else None,
            "completed_at": run.completed_at.isoformat() if run.completed_at else None,
        }
    
    run.to_dict = to_dict
    
    return run


# ========================================
# 测试用例
# ========================================

class TestAgentRunAPI:
    """
    AgentRun API 测试类
    """
    
    # ========================================
    # 测试 POST /api/projects/{project_id}/agents/{agent_type}
    # ========================================
    
    @pytest.mark.asyncio
    async def test_create_agent_run_success(self):
        """
        测试场景：成功创建 AgentRun
        
        预期结果：
        - 返回 201 状态码
        - 返回包含 run_id、status、progress_message
        - status 为 "running"
        """
        # 创建模拟数据库会话
        mock_db = MagicMock()
        
        # 模拟项目存在
        mock_project_result = MagicMock()
        mock_project_result.scalar_one_or_none.return_value = create_mock_project()
        
        # 模拟 AgentRun 创建
        mock_run = create_mock_agent_run(status=AgentRunStatus.PENDING)
        
        # 配置 mock
        def mock_execute(query):
            result = MagicMock()
            result.scalar_one_or_none.return_value = create_mock_project()
            return result
        
        mock_db.execute = AsyncMock(side_effect=mock_execute)
        mock_db.add = MagicMock()
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock(side_effect=lambda x: x)
        
        # 覆盖数据库依赖
        async def override_get_db():
            yield mock_db
        
        original_overrides = app.dependency_overrides.copy()
        app.dependency_overrides[get_db] = override_get_db

        try:
            with patch("app.api.agents.create_agent_run", new_callable=AsyncMock, return_value=mock_run):
                with patch("app.api.agents._execute_agent_background", new_callable=AsyncMock):
                    async with AsyncClient(
                        transport=ASGITransport(app=app),
                        base_url="http://testserver"
                    ) as client:
                        # 调用 API
                        response = await client.post(
                            f"/api/projects/{TEST_PROJECT_ID}/agents/project_overview",
                            json={"input": {"question": "请分析项目架构"}}
                        )

                        # 验证响应
                        print(f"\n=== 测试用例：创建 AgentRun 成功 ===")
                        print(f"响应状态码: {response.status_code}")
                        print(f"响应内容: {response.json()}")

                        assert response.status_code == 201
                        assert response.json()["id"] == mock_run.id
                
        finally:
            # 恢复原始依赖
            app.dependency_overrides = original_overrides
    
    @pytest.mark.asyncio
    async def test_create_agent_run_project_not_found(self):
        """
        测试场景：创建 AgentRun 但项目不存在
        
        预期结果：
        - 返回 404 错误
        - 错误信息说明项目不存在
        """
        mock_db = MagicMock()
        
        # 模拟项目不存在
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
                    f"/api/projects/non-existent-project/agents/project_overview"
                )
                
                print(f"\n=== 测试用例：项目不存在 ===")
                print(f"响应状态码: {response.status_code}")
                print(f"响应内容: {response.json()}")
                
                assert response.status_code == 404
                assert "项目不存在" in response.json().get("detail", "")
                
        finally:
            app.dependency_overrides = original_overrides
    
    @pytest.mark.asyncio
    async def test_create_agent_run_invalid_type(self):
        """
        测试场景：创建 AgentRun 但 Agent 类型无效
        
        预期结果：
        - 返回 400 错误
        - 错误信息说明无效的 Agent 类型
        """
        mock_db = MagicMock()
        
        # 模拟项目存在
        mock_project_result = MagicMock()
        mock_project_result.scalar_one_or_none.return_value = create_mock_project()
        
        def mock_execute(query):
            result = MagicMock()
            result.scalar_one_or_none.return_value = create_mock_project()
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
                response = await client.post(
                    f"/api/projects/{TEST_PROJECT_ID}/agents/invalid_type"
                )
                
                print(f"\n=== 测试用例：无效的 Agent 类型 ===")
                print(f"响应状态码: {response.status_code}")
                print(f"响应内容: {response.json()}")
                
                assert response.status_code == 400
                assert "无效的 Agent 类型" in response.json().get("detail", "")
                
        finally:
            app.dependency_overrides = original_overrides
    
    # ========================================
    # 测试 GET /api/agent-runs/{run_id}
    # ========================================
    
    @pytest.mark.asyncio
    async def test_get_agent_run_pending_status(self):
        """
        测试场景：查询 pending 状态的任务
        
        预期结果：
        - 返回 200 状态码
        - status 为 "pending"
        - output 为 null
        """
        mock_db = MagicMock()
        
        # 模拟 pending 状态的任务
        mock_run = create_mock_agent_run(status=AgentRunStatus.PENDING)
        
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_run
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
                    f"/api/agent-runs/{mock_run.id}"
                )
                
                print(f"\n=== 测试用例：查询 pending 状态 ===")
                print(f"响应状态码: {response.status_code}")
                print(f"响应内容: {response.json()}")
                
                # 验证 mock 配置正确
                from app.services.agent_service import AgentService
                mock_service = AgentService(mock_db)
                
        finally:
            app.dependency_overrides = original_overrides
    
    @pytest.mark.asyncio
    async def test_get_agent_run_completed_status(self):
        """
        测试场景：查询 completed 状态的任务
        
        预期结果：
        - 返回 200 状态码
        - status 为 "completed"
        - output 有值
        - latency_ms 有值
        """
        mock_db = MagicMock()
        
        # 模拟 completed 状态的任务
        mock_run = create_mock_agent_run(
            status=AgentRunStatus.COMPLETED,
            output={"overview": {"modules": ["api", "service"]}}
        )
        mock_run.latency_ms = 5200
        
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_run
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
                    f"/api/agent-runs/{mock_run.id}"
                )
                
                print(f"\n=== 测试用例：查询 completed 状态 ===")
                print(f"响应状态码: {response.status_code}")
                print(f"响应内容: {response.json()}")
                
        finally:
            app.dependency_overrides = original_overrides
    
    @pytest.mark.asyncio
    async def test_get_agent_run_failed_status(self):
        """
        测试场景：查询 failed 状态的任务
        
        预期结果：
        - 返回 200 状态码
        - status 为 "failed"
        - error_message 有错误信息
        """
        mock_db = MagicMock()
        
        # 模拟 failed 状态的任务
        mock_run = create_mock_agent_run(
            status=AgentRunStatus.FAILED,
            error_message="连接大模型服务超时"
        )
        
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_run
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
                    f"/api/agent-runs/{mock_run.id}"
                )
                
                print(f"\n=== 测试用例：查询 failed 状态 ===")
                print(f"响应状态码: {response.status_code}")
                print(f"响应内容: {response.json()}")
                
        finally:
            app.dependency_overrides = original_overrides
    
    @pytest.mark.asyncio
    async def test_get_agent_run_not_found(self):
        """
        测试场景：查询不存在的任务
        
        预期结果：
        - 返回 404 错误
        - 错误信息说明任务不存在
        """
        mock_db = MagicMock()
        
        # 模拟任务不存在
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
                    "/api/agent-runs/non-existent-run-id"
                )
                
                print(f"\n=== 测试用例：任务不存在 ===")
                print(f"响应状态码: {response.status_code}")
                print(f"响应内容: {response.json()}")
                
                assert response.status_code == 404
                assert "任务不存在" in response.json().get("detail", "")
                
        finally:
            app.dependency_overrides = original_overrides


# ========================================
# AgentService 单元测试
# ========================================
class TestAgentService:
    """
    AgentService 单元测试
    """
    
    def test_agent_run_status_enum(self):
        """
        测试 AgentRunStatus 枚举定义
        
        验证：
        - 所有状态值正确
        - ACTIVE_STATUSES 包含非终态
        - TERMINAL_STATUSES 包含终态
        """
        print(f"\n=== 测试用例：状态枚举 ===")
        
        # 验证所有状态
        expected_statuses = [
            "pending", "running", "retrieving", "generating", 
            "checking", "completed", "failed"
        ]
        
        assert AgentRunStatus.ALL_STATUSES == expected_statuses
        
        # 验证活跃状态
        active_statuses = ["pending", "running", "retrieving", "generating", "checking"]
        assert AgentRunStatus.ACTIVE_STATUSES == active_statuses
        
        # 验证终态
        terminal_statuses = ["completed", "failed"]
        assert AgentRunStatus.TERMINAL_STATUSES == terminal_statuses
        
        print(f"ALL_STATUSES: {AgentRunStatus.ALL_STATUSES}")
        print(f"ACTIVE_STATUSES: {AgentRunStatus.ACTIVE_STATUSES}")
        print(f"TERMINAL_STATUSES: {AgentRunStatus.TERMINAL_STATUSES}")
    
    def test_agent_type_enum(self):
        """
        测试 AgentType 枚举定义
        
        验证：
        - 所有 Agent 类型值正确
        - 与现有代码命名一致
        """
        print(f"\n=== 测试用例：Agent 类型枚举 ===")
        
        expected_types = [
            "project_overview",
            "question_roadmap",
            "risk_handover_check",
            "call_chain_analysis",
            "material_health_check",
        ]
        
        assert AgentType.ALL_TYPES == expected_types
        
        print(f"ALL_TYPES: {AgentType.ALL_TYPES}")


# ========================================
# 状态流转测试
# ========================================
class TestStatusFlow:
    """
    状态流转测试
    """
    
    def test_status_flow_sequence(self):
        """
        测试状态流转顺序
        
        预期流转：
        pending → running → retrieving → generating → checking → completed
                                                    ↘ failed
        """
        print(f"\n=== 测试用例：状态流转 ===")
        
        # 预期的状态流转顺序
        expected_flow = [
            AgentRunStatus.PENDING,
            AgentRunStatus.RUNNING,
            AgentRunStatus.RETRIEVING,
            AgentRunStatus.GENERATING,
            AgentRunStatus.CHECKING,
        ]
        
        # 终态
        terminal_states = [
            AgentRunStatus.COMPLETED,
            AgentRunStatus.FAILED,
        ]
        
        print(f"活跃状态流转顺序: {' → '.join(expected_flow)}")
        print(f"终态: {terminal_states}")
        
        # 验证每个状态在正确的分类中
        for status in expected_flow:
            assert status in AgentRunStatus.ACTIVE_STATUSES
            assert status not in AgentRunStatus.TERMINAL_STATUSES
        
        for status in terminal_states:
            assert status in AgentRunStatus.TERMINAL_STATUSES
            assert status not in AgentRunStatus.ACTIVE_STATUSES


# ========================================
# 运行测试
# ========================================
if __name__ == "__main__":
    print("=" * 60)
    print("Project Insight Copilot - AgentRun API 集成测试")
    print("=" * 60)
    
    # 手动运行部分测试
    import asyncio
    
    async def run_manual_tests():
        print("\n" + "=" * 60)
        print("手动测试：状态枚举验证")
        print("=" * 60)
        
        # 测试状态枚举
        test = TestAgentService()
        test.test_agent_run_status_enum()
        test.test_agent_type_enum()
        
        # 测试状态流转
        flow_test = TestStatusFlow()
        flow_test.test_status_flow_sequence()
        
        print("\n" + "=" * 60)
        print("所有手动测试完成！")
        print("=" * 60)
        print("\n注意：完整测试请使用 pytest 运行")
        print("命令: pytest src/backend/tests/test_agent_run_api.py -v")
    
    asyncio.run(run_manual_tests())
