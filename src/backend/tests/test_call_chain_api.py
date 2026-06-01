# ========================================
# Project Insight Copilot v0.2
# Call Chain API 测试
# ========================================
# 测试调用链分析 API 和问题识别逻辑
# ========================================

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from httpx import AsyncClient, ASGITransport
from typing import List, Dict, Any, Optional
from uuid import uuid4

from app.main import app
from app.database import get_db
from app.models.project import Project
from app.models.agent_run import AgentRun, AgentRunStatus, AgentType
from app.services.call_chain_agent_service import CallChainAgentService


# ========================================
# 测试配置
# ========================================
TEST_PROJECT_ID = "test-project-call-chain"


# ========================================
# 辅助函数
# ========================================
def create_mock_project(project_id: str = TEST_PROJECT_ID) -> Project:
    """创建模拟的 Project 对象"""
    project = MagicMock(spec=Project)
    project.id = project_id
    project.name = "测试项目"
    project.status = "active"
    return project


def create_mock_agent_run(
    run_id: str = None,
    project_id: str = TEST_PROJECT_ID,
    agent_type: str = AgentType.CALL_CHAIN_ANALYSIS,
    status: str = AgentRunStatus.PENDING,
    output: Optional[Dict[str, Any]] = None,
) -> AgentRun:
    """创建模拟的 AgentRun 对象"""
    run = MagicMock(spec=AgentRun)
    run.id = run_id or str(uuid4())
    run.project_id = project_id
    run.agent_type = agent_type
    run.status = status
    run.progress_message = f"状态: {status}"
    run.input = {"question": "测试问题"}
    run.output = output
    run.citations = []
    run.token_usage = 0
    run.latency_ms = None
    run.created_at = None
    run.completed_at = None
    return run


# ========================================
# API 测试
# ========================================
class TestCallChainAPI:
    """调用链分析 API 测试类"""

    @pytest.mark.asyncio
    async def test_create_call_chain_task_success(self):
        """
        测试场景：成功创建调用链分析任务
        
        预期结果：
        - 返回 201 状态码
        - 返回包含 run_id、status、progress_message
        """
        mock_db = MagicMock()
        
        # 模拟项目存在
        def mock_execute(query):
            result = MagicMock()
            result.scalar_one_or_none.return_value = create_mock_project()
            return result
        
        mock_db.execute = AsyncMock(side_effect=mock_execute)
        mock_db.add = MagicMock()
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock(side_effect=lambda x: x)
        
        async def override_get_db():
            yield mock_db
        
        original_overrides = app.dependency_overrides.copy()
        app.dependency_overrides[get_db] = override_get_db
        
        try:
            mock_run = create_mock_agent_run()
            with patch("app.api.agents.create_agent_run", new_callable=AsyncMock, return_value=mock_run):
                with patch("app.api.agents._execute_agent_background", new_callable=AsyncMock):
                    async with AsyncClient(
                        transport=ASGITransport(app=app),
                        base_url="http://testserver"
                    ) as client:
                        # 使用便捷路由
                        response = await client.post(
                            f"/api/projects/{TEST_PROJECT_ID}/agents/call-chain",
                            json={"input": {"question": "用户登录的调用链是什么？"}}
                        )

                        print(f"\n=== 测试用例：创建调用链任务成功 ===")
                        print(f"响应状态码: {response.status_code}")
                        print(f"响应内容: {response.json()}")

                        # 验证响应结构
                        assert response.status_code == 201
                        response_data = response.json()
                        assert response_data["id"] == mock_run.id
                        assert "status" in response_data
                        assert "progress_message" in response_data
                
        finally:
            app.dependency_overrides = original_overrides

    @pytest.mark.asyncio
    async def test_create_call_chain_task_with_generic_route(self):
        """
        测试场景：使用通用路由创建调用链分析任务
        
        预期结果：
        - 返回 201 状态码
        """
        mock_db = MagicMock()
        
        def mock_execute(query):
            result = MagicMock()
            result.scalar_one_or_none.return_value = create_mock_project()
            return result
        
        mock_db.execute = AsyncMock(side_effect=mock_execute)
        mock_db.add = MagicMock()
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock(side_effect=lambda x: x)
        
        async def override_get_db():
            yield mock_db
        
        original_overrides = app.dependency_overrides.copy()
        app.dependency_overrides[get_db] = override_get_db
        
        try:
            mock_run = create_mock_agent_run()
            with patch("app.api.agents.create_agent_run", new_callable=AsyncMock, return_value=mock_run):
                with patch("app.api.agents._execute_agent_background", new_callable=AsyncMock):
                    async with AsyncClient(
                        transport=ASGITransport(app=app),
                        base_url="http://testserver"
                    ) as client:
                        # 使用通用路由
                        response = await client.post(
                            f"/api/projects/{TEST_PROJECT_ID}/agents/call_chain_analysis",
                            json={"input": {"question": "数据从入口到存储的执行路径是怎样的？"}}
                        )

                        print(f"\n=== 测试用例：通用路由创建调用链任务 ===")
                        print(f"响应状态码: {response.status_code}")
                        print(f"响应内容: {response.json()}")

                        assert response.status_code == 201
                
        finally:
            app.dependency_overrides = original_overrides

    @pytest.mark.asyncio
    async def test_create_call_chain_task_project_not_found(self):
        """
        测试场景：项目不存在时创建调用链任务
        
        预期结果：
        - 返回 404 错误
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
                    "/api/projects/non-existent-project/agents/call-chain"
                )
                
                print(f"\n=== 测试用例：项目不存在 ===")
                print(f"响应状态码: {response.status_code}")
                print(f"响应内容: {response.json()}")
                
                assert response.status_code == 404
                
        finally:
            app.dependency_overrides = original_overrides


# ========================================
# 问题识别逻辑测试
# ========================================
class TestCallChainQuestionRecognition:
    """调用链问题识别测试类"""

    def setup_method(self):
        """每个测试前初始化服务"""
        self.mock_db = MagicMock()
        self.service = CallChainAgentService(self.mock_db, TEST_PROJECT_ID)

    def test_is_call_chain_question_with_call_chain_keyword(self):
        """
        测试场景：包含「调用链」关键词的问题
        
        预期结果：
        - 识别为调用链问题
        - 置信度 > 0
        """
        test_cases = [
            "用户登录的调用链是什么？",
            "请分析订单创建的调用链",
            "这个接口的调用链能帮我梳理一下吗？",
            "call chain of user login",
        ]
        
        print(f"\n=== 测试用例：包含调用链关键词的问题 ===")
        for question in test_cases:
            is_call_chain, confidence, keywords = self.service.is_call_chain_question(question)
            print(f"问题: {question}")
            print(f"  是调用链问题: {is_call_chain}, 置信度: {confidence}, 关键词: {keywords}")
            assert is_call_chain == True
            assert confidence > 0

    def test_is_call_chain_question_with_execution_path_keyword(self):
        """
        测试场景：包含「执行路径」关键词的问题
        
        预期结果：
        - 识别为调用链问题
        """
        test_cases = [
            "数据从入口到存储的执行路径是怎样的？",
            "请描述一下请求的执行路径",
            "这个功能的执行路径是什么？",
            "execution flow of the request",
        ]
        
        print(f"\n=== 测试用例：包含执行路径关键词的问题 ===")
        for question in test_cases:
            is_call_chain, confidence, keywords = self.service.is_call_chain_question(question)
            print(f"问题: {question}")
            print(f"  是调用链问题: {is_call_chain}, 置信度: {confidence}, 关键词: {keywords}")
            assert is_call_chain == True

    def test_is_call_chain_question_with_entry_point_keyword(self):
        """
        测试场景：包含「入口方法」关键词的问题
        
        预期结果：
        - 识别为调用链问题
        """
        test_cases = [
            "这个功能的入口方法是什么？",
            "入口在哪里？",
            "从哪里开始执行？",
            "entry point of this module",
        ]
        
        print(f"\n=== 测试用例：包含入口方法关键词的问题 ===")
        for question in test_cases:
            is_call_chain, confidence, keywords = self.service.is_call_chain_question(question)
            print(f"问题: {question}")
            print(f"  是调用链问题: {is_call_chain}, 置信度: {confidence}, 关键词: {keywords}")
            assert is_call_chain == True

    def test_is_call_chain_question_with_method_call_keyword(self):
        """
        测试场景：包含「类方法调用关系」关键词的问题
        
        预期结果：
        - 识别为调用链问题
        """
        test_cases = [
            "这些类方法的调用关系是怎样的？",
            "谁调用了这个方法？",
            "这个方法被谁调用？",
            "who calls this method",
        ]
        
        print(f"\n=== 测试用例：包含方法调用关键词的问题 ===")
        for question in test_cases:
            is_call_chain, confidence, keywords = self.service.is_call_chain_question(question)
            print(f"问题: {question}")
            print(f"  是调用链问题: {is_call_chain}, 置信度: {confidence}, 关键词: {keywords}")
            assert is_call_chain == True

    def test_is_call_chain_question_with_code_path_keyword(self):
        """
        测试场景：包含「代码路径」关键词的问题
        
        预期结果：
        - 识别为调用链问题
        """
        test_cases = [
            "这个功能的代码路径是什么？",
            "请梳理一下代码路径",
            "code path for this feature",
        ]
        
        print(f"\n=== 测试用例：包含代码路径关键词的问题 ===")
        for question in test_cases:
            is_call_chain, confidence, keywords = self.service.is_call_chain_question(question)
            print(f"问题: {question}")
            print(f"  是调用链问题: {is_call_chain}, 置信度: {confidence}, 关键词: {keywords}")
            assert is_call_chain == True

    def test_is_not_call_chain_question(self):
        """
        测试场景：非调用链问题
        
        预期结果：
        - 不识别为调用链问题
        """
        test_cases = [
            "这个项目的目标是什么？",
            "请解释一下这段文档的意思",
            "有什么风险需要注意？",
            "资料完整吗？",
            "这个模块是做什么的？",
            "项目背景介绍一下",
        ]
        
        print(f"\n=== 测试用例：非调用链问题 ===")
        for question in test_cases:
            is_call_chain, confidence, keywords = self.service.is_call_chain_question(question)
            print(f"问题: {question}")
            print(f"  是调用链问题: {is_call_chain}, 置信度: {confidence}, 关键词: {keywords}")
            assert is_call_chain == False

    def test_empty_question(self):
        """
        测试场景：空问题
        
        预期结果：
        - 不识别为调用链问题
        - 置信度为 0
        """
        test_cases = [
            "",
            "   ",
            None,
        ]
        
        print(f"\n=== 测试用例：空问题 ===")
        for question in test_cases:
            is_call_chain, confidence, keywords = self.service.is_call_chain_question(question)
            print(f"问题: '{question}'")
            print(f"  是调用链问题: {is_call_chain}, 置信度: {confidence}")
            assert is_call_chain == False
            assert confidence == 0.0

    def test_get_non_call_chain_hint(self):
        """
        测试场景：生成非调用链问题提示
        
        预期结果：
        - 提示包含正确的信息
        - 包含用户问题
        """
        question = "这个项目的目标是什么？"
        hint = self.service.get_non_call_chain_hint(question)
        
        print(f"\n=== 测试用例：非调用链问题提示 ===")
        print(f"提示内容:\n{hint}")
        
        assert "调用链分析" in hint
        assert question in hint
        assert "建议" in hint

    def test_get_call_chain_mvp_hint(self):
        """
        测试场景：生成 MVP 版本提示
        
        预期结果：
        - 提示包含能力说明和限制
        - 明确说明不实现 AST 和 GraphRAG
        - 不声称可以精准分析所有调用链
        """
        hint = self.service.get_call_chain_mvp_hint()
        
        print(f"\n=== 测试用例：MVP 版本提示 ===")
        print(f"提示内容:\n{hint}")
        
        # 验证能力说明
        assert "MVP 版本" in hint
        assert "✓ 可以识别调用链类问题" in hint
        
        # 验证限制说明（遵循禁止事项）
        assert "✗ 不进行 AST 级代码解析" in hint
        assert "✗ 不使用 GraphRAG 技术" in hint
        assert "✗ 不声称可以精准分析所有调用链" in hint
        assert "✗ 资料不足时不会编造调用链路" in hint

    def test_fuzzy_question_recognition(self):
        """
        测试场景：模糊/口语化问题识别
        
        预期结果：
        - 能够识别口语化的调用链问题
        - 支持"怎么走"、"怎么跑"等模糊表达
        - 支持正则模式匹配
        """
        test_cases = [
            # 口语化表达
            ("用户登录怎么走", True, "模糊表达：怎么走"),
            ("这个功能怎么跑", True, "模糊表达：怎么跑"),
            ("数据怎么传递", True, "模糊表达：怎么传递"),
            ("经过哪些方法", True, "模式：经过哪些"),
            ("从入口到出口怎么执行", True, "模式：从...到..."),
            ("创建订单的流程是怎样的", True, "模式：xxx的流程"),
            ("这个接口如何调用", True, "模式：如何调用"),
            # 非调用链问题
            ("这个项目的目标是什么", False, "非调用链问题"),
            ("怎么安装这个项目", False, "非调用链问题"),
        ]
        
        print(f"\n=== 测试用例：模糊问题识别 ===")
        for question, expected, description in test_cases:
            is_call_chain, confidence, keywords = self.service.is_call_chain_question(question)
            status = "✓" if is_call_chain == expected else "✗"
            print(f"{status} [{description}] '{question}' -> {is_call_chain} (置信度: {confidence:.2f})")
            assert is_call_chain == expected, f"失败: {question}"

    def test_strong_keyword_single_match(self):
        """
        测试场景：单个强关键词匹配
        
        预期结果：
        - 单个强关键词（如"调用链"）也能识别为调用链问题
        """
        test_cases = [
            ("调用链", True),
            ("执行路径", True),
            ("代码路径", True),
            ("call chain", True),
            ("execution flow", True),
        ]
        
        print(f"\n=== 测试用例：单个强关键词匹配 ===")
        for question, expected in test_cases:
            is_call_chain, confidence, keywords = self.service.is_call_chain_question(question)
            status = "✓" if is_call_chain == expected else "✗"
            print(f"{status} '{question}' -> {is_call_chain} (置信度: {confidence:.2f})")
            assert is_call_chain == expected


# ========================================
# 调用链 Agent 执行测试
# ========================================
class TestCallChainAgentExecution:
    """调用链 Agent 执行测试类"""

    @pytest.mark.asyncio
    async def test_execute_with_call_chain_question(self):
        """
        测试场景：执行调用链问题
        
        预期结果：
        - 返回包含调用链分析框架
        - is_non_call_chain_question 为 False
        - 包含 MVP 提示
        """
        mock_db = MagicMock()
        service = CallChainAgentService(mock_db, TEST_PROJECT_ID)
        
        question = "用户登录的调用链是什么？"
        output, citations, token_usage = await service.execute(question)
        
        print(f"\n=== 测试用例：执行调用链问题 ===")
        print(f"问题: {question}")
        print(f"Output keys: {output.keys()}")
        print(f"Summary (前200字): {output['summary'][:200]}...")
        print(f"is_non_call_chain_question: {output['is_non_call_chain_question']}")
        print(f"mvp_version: {output['mvp_version']}")
        
        assert output["is_non_call_chain_question"] == False
        assert output["mvp_version"] == True
        assert "调用链分析问题" in output["summary"]
        assert citations == []
        assert token_usage == 0

    @pytest.mark.asyncio
    async def test_execute_with_non_call_chain_question(self):
        """
        测试场景：执行非调用链问题
        
        预期结果：
        - is_non_call_chain_question 为 True
        - 包含非调用链问题提示
        """
        mock_db = MagicMock()
        service = CallChainAgentService(mock_db, TEST_PROJECT_ID)
        
        question = "这个项目的目标是什么？"
        output, citations, token_usage = await service.execute(question)
        
        print(f"\n=== 测试用例：执行非调用链问题 ===")
        print(f"问题: {question}")
        print(f"is_non_call_chain_question: {output['is_non_call_chain_question']}")
        print(f"non_call_chain_hint (前100字): {output['non_call_chain_hint'][:100]}...")
        
        assert output["is_non_call_chain_question"] == True
        assert output["non_call_chain_hint"] is not None
        assert "调用链分析" in output["non_call_chain_hint"]
        assert question in output["non_call_chain_hint"]

    @pytest.mark.asyncio
    async def test_execute_without_question(self):
        """
        测试场景：不提供问题执行
        
        预期结果：
        - 返回通用提示
        - 包含示例问题
        """
        mock_db = MagicMock()
        service = CallChainAgentService(mock_db, TEST_PROJECT_ID)
        
        output, citations, token_usage = await service.execute(None)
        
        print(f"\n=== 测试用例：不提供问题执行 ===")
        print(f"Summary (前200字): {output['summary'][:200]}...")
        print(f"推荐问题数量: {len(output['recommended_questions'])}")
        
        assert "调用链分析任务已创建" in output["summary"]
        assert len(output["recommended_questions"]) > 0

    @pytest.mark.asyncio
    async def test_execute_capabilities_flag(self):
        """
        测试场景：验证能力标记
        
        预期结果：
        - ast_parsing 为 False
        - graph_rag 为 False
        - precise_analysis 为 False
        """
        mock_db = MagicMock()
        service = CallChainAgentService(mock_db, TEST_PROJECT_ID)
        
        output, _, _ = await service.execute("用户登录的调用链是什么？")
        
        print(f"\n=== 测试用例：能力标记 ===")
        print(f"Capabilities: {output['capabilities']}")
        
        assert output["capabilities"]["ast_parsing"] == False
        assert output["capabilities"]["graph_rag"] == False
        assert output["capabilities"]["precise_analysis"] == False

    @pytest.mark.asyncio
    async def test_health_level_in_output(self):
        """
        测试场景：输出中包含健康度等级
        
        预期结果：
        - 输出中包含 health_level 字段
        - 默认值为 unknown
        """
        mock_db = MagicMock()
        service = CallChainAgentService(mock_db, TEST_PROJECT_ID)
        
        output, _, _ = await service.execute("用户登录的调用链是什么？")
        
        print(f"\n=== 测试用例：健康度等级输出 ===")
        print(f"health_level: {output.get('health_level')}")
        
        assert "health_level" in output
        assert output["health_level"] == "unknown"

    def test_health_level_classification(self):
        """
        测试场景：健康度等级分类
        
        预期结果：
        - 能够正确根据分数分类健康度等级
        """
        mock_db = MagicMock()
        service = CallChainAgentService(mock_db, TEST_PROJECT_ID)
        
        test_cases = [
            (90, "excellent"),
            (75, "good"),
            (60, "fair"),
            (40, "poor"),
            (20, "critical"),
            (None, "unknown"),
        ]
        
        print(f"\n=== 测试用例：健康度等级分类 ===")
        for score, expected_level in test_cases:
            mock_report = MagicMock()
            mock_report.health_score = score
            level = service._get_health_level(mock_report)
            status = "✓" if level == expected_level else "✗"
            print(f"{status} 分数 {score} -> {level} (预期: {expected_level})")
            assert level == expected_level


# ========================================
# 状态流转测试
# ========================================
class TestCallChainStatusFlow:
    """调用链任务状态流转测试类"""

    def test_expected_status_flow(self):
        """
        测试场景：预期的状态流转
        
        预期流转：
        pending → running → retrieving → generating → checking → completed
        """
        print(f"\n=== 测试用例：预期状态流转 ===")
        
        # 调用链分析的状态流转
        expected_flow = [
            AgentRunStatus.PENDING,      # 任务已创建
            AgentRunStatus.RUNNING,      # 开始执行
            AgentRunStatus.RETRIEVING,   # 识别问题类型、检查资料健康度
            AgentRunStatus.GENERATING,   # 生成分析框架
            AgentRunStatus.CHECKING,     # Guardrail 检查
            AgentRunStatus.COMPLETED,    # 任务完成
        ]
        
        print(f"调用链分析状态流转: {' → '.join(expected_flow)}")
        
        # 验证每个状态都存在
        for status in expected_flow:
            assert status in AgentRunStatus.ALL_STATUSES


# ========================================
# 输出结构验证测试
# ========================================
class TestCallChainOutputStructure:
    """调用链输出结构验证测试类"""

    def setup_method(self):
        """每个测试前初始化服务"""
        self.mock_db = MagicMock()
        self.service = CallChainAgentService(self.mock_db, TEST_PROJECT_ID)

    def test_output_contains_all_required_sections(self):
        """
        测试场景：验证输出包含所有必需的7个部分
        
        预期结果：
        - 包含 summary
        - 包含 confirmed_steps
        - 包含 inferred_steps
        - 包含 unknown_steps
        - 包含 involved_files
        - 包含 missing_information
        - 包含 recommended_questions
        """
        import asyncio
        
        output, _, _ = asyncio.run(self.service.execute("用户登录的调用链是什么？"))
        
        print(f"\n=== 测试用例：输出包含所有必需部分 ===")
        print(f"输出键: {list(output.keys())}")
        
        required_sections = [
            "summary",
            "confirmed_steps",
            "inferred_steps",
            "unknown_steps",
            "involved_files",
            "missing_information",
            "recommended_questions",
        ]
        
        for section in required_sections:
            assert section in output, f"缺少必需字段: {section}"
            print(f"✓ 包含 {section}")

    def test_confirmed_step_validation(self):
        """
        测试场景：验证 Confirmed Step 必须有 file_path + line_range
        
        预期结果：
        - 缺少 file_path 或 line_range 的 Confirmed Step 会被降级为 Inferred
        - 降级后的步骤会包含推断原因
        """
        from app.services.call_chain_agent_service import (
            CallChainStep,
            CallStepEvidenceLevel,
        )
        
        # 创建一个缺少 file_path 的 Confirmed Step
        invalid_step = CallChainStep(
            step_number=1,
            description="调用用户验证方法",
            evidence_level=CallStepEvidenceLevel.CONFIRMED,
            file_path=None,  # 缺少 file_path
            line_range="10-25",
        )
        
        is_valid, error_msg = self.service._validate_confirmed_step(invalid_step)
        
        print(f"\n=== 测试用例：Confirmed Step 验证（缺少 file_path） ===")
        print(f"验证结果: {is_valid}, 错误信息: {error_msg}")
        
        assert is_valid == False
        assert "缺少 file_path" in error_msg

    def test_confirmed_step_validation_with_missing_line_range(self):
        """
        测试场景：验证缺少 line_range 的 Confirmed Step
        """
        from app.services.call_chain_agent_service import (
            CallChainStep,
            CallStepEvidenceLevel,
        )
        
        invalid_step = CallChainStep(
            step_number=1,
            description="调用用户验证方法",
            evidence_level=CallStepEvidenceLevel.CONFIRMED,
            file_path="src/auth/service.py",
            line_range=None,  # 缺少 line_range
        )
        
        is_valid, error_msg = self.service._validate_confirmed_step(invalid_step)
        
        print(f"\n=== 测试用例：Confirmed Step 验证（缺少 line_range） ===")
        print(f"验证结果: {is_valid}, 错误信息: {error_msg}")
        
        assert is_valid == False
        assert "缺少 line_range" in error_msg

    def test_confirmed_step_validation_success(self):
        """
        测试场景：验证正确的 Confirmed Step
        """
        from app.services.call_chain_agent_service import (
            CallChainStep,
            CallStepEvidenceLevel,
        )
        
        valid_step = CallChainStep(
            step_number=1,
            description="调用用户验证方法",
            evidence_level=CallStepEvidenceLevel.CONFIRMED,
            file_path="src/auth/service.py",
            line_range="10-25",
        )
        
        is_valid, error_msg = self.service._validate_confirmed_step(valid_step)
        
        print(f"\n=== 测试用例：Confirmed Step 验证（成功） ===")
        print(f"验证结果: {is_valid}, 错误信息: {error_msg}")
        
        assert is_valid == True
        assert error_msg is None

    def test_inferred_step_validation(self):
        """
        测试场景：验证 Inferred Step 必须有推断原因
        
        预期结果：
        - 缺少 reason 的 Inferred Step 验证失败
        """
        from app.services.call_chain_agent_service import (
            CallChainStep,
            CallStepEvidenceLevel,
        )
        
        invalid_step = CallChainStep(
            step_number=2,
            description="调用数据库存储用户信息",
            evidence_level=CallStepEvidenceLevel.INFERRED,
            reason=None,  # 缺少推断原因
        )
        
        is_valid, error_msg = self.service._validate_inferred_step(invalid_step)
        
        print(f"\n=== 测试用例：Inferred Step 验证（缺少 reason） ===")
        print(f"验证结果: {is_valid}, 错误信息: {error_msg}")
        
        assert is_valid == False
        assert "缺少推断原因" in error_msg

    def test_inferred_step_validation_success(self):
        """
        测试场景：验证正确的 Inferred Step
        """
        from app.services.call_chain_agent_service import (
            CallChainStep,
            CallStepEvidenceLevel,
        )
        
        valid_step = CallChainStep(
            step_number=2,
            description="调用数据库存储用户信息",
            evidence_level=CallStepEvidenceLevel.INFERRED,
            reason="基于用户登录流程的常见模式推断，一般验证通过后会存储用户信息",
        )
        
        is_valid, error_msg = self.service._validate_inferred_step(valid_step)
        
        print(f"\n=== 测试用例：Inferred Step 验证（成功） ===")
        print(f"验证结果: {is_valid}, 错误信息: {error_msg}")
        
        assert is_valid == True
        assert error_msg is None

    def test_result_to_dict_contains_stats(self):
        """
        测试场景：验证输出包含统计信息
        
        预期结果：
        - stats 字段包含 total_steps, confirmed_count, inferred_count, unknown_count, involved_files_count
        """
        import asyncio
        
        output, _, _ = asyncio.run(self.service.execute("用户登录的调用链是什么？"))
        
        print(f"\n=== 测试用例：输出包含统计信息 ===")
        print(f"统计信息: {output.get('stats')}")
        
        assert "stats" in output
        stats = output["stats"]
        assert "total_steps" in stats
        assert "confirmed_count" in stats
        assert "inferred_count" in stats
        assert "unknown_count" in stats
        assert "involved_files_count" in stats

    def test_output_contains_capabilities(self):
        """
        测试场景：验证输出包含能力说明
        
        预期结果：
        - capabilities 字段包含 ast_parsing, graph_rag, precise_analysis
        - MVP 版本均为 False
        """
        import asyncio
        
        output, _, _ = asyncio.run(self.service.execute("用户登录的调用链是什么？"))
        
        print(f"\n=== 测试用例：输出包含能力说明 ===")
        print(f"能力说明: {output.get('capabilities')}")
        
        assert "capabilities" in output
        caps = output["capabilities"]
        assert caps["ast_parsing"] == False
        assert caps["graph_rag"] == False
        assert caps["precise_analysis"] == False

    def test_output_contains_mvp_version_flag(self):
        """
        测试场景：验证输出包含 MVP 版本标记
        
        预期结果：
        - mvp_version 为 True
        """
        import asyncio
        
        output, _, _ = asyncio.run(self.service.execute("用户登录的调用链是什么？"))
        
        print(f"\n=== 测试用例：输出包含 MVP 版本标记 ===")
        print(f"mvp_version: {output.get('mvp_version')}")
        
        assert "mvp_version" in output
        assert output["mvp_version"] == True

    def test_output_array_fields_are_lists(self):
        """
        测试场景：验证所有数组字段都是列表类型
        
        预期结果：
        - confirmed_steps, inferred_steps, unknown_steps 等都是列表
        """
        import asyncio
        
        output, _, _ = asyncio.run(self.service.execute("用户登录的调用链是什么？"))
        
        print(f"\n=== 测试用例：数组字段类型验证 ===")
        
        array_fields = [
            "confirmed_steps",
            "inferred_steps", 
            "unknown_steps",
            "involved_files",
            "missing_information",
            "recommended_questions",
            "recalled_files",
            "suggested_materials",
        ]
        
        for field in array_fields:
            assert field in output, f"缺少字段: {field}"
            assert isinstance(output[field], list), f"{field} 不是列表类型"
            print(f"✓ {field} 是列表类型，长度: {len(output[field])}")


# ========================================
# 运行测试
# ========================================
if __name__ == "__main__":
    print("=" * 60)
    print("Project Insight Copilot - 调用链分析 API 测试")
    print("=" * 60)
    
    # 手动运行部分测试
    async def run_manual_tests():
        print("\n" + "=" * 60)
        print("手动测试：问题识别逻辑")
        print("=" * 60)
        
        recognition_test = TestCallChainQuestionRecognition()
        recognition_test.setup_method()
        
        # 测试调用链问题识别
        recognition_test.test_is_call_chain_question_with_call_chain_keyword()
        recognition_test.test_is_call_chain_question_with_execution_path_keyword()
        recognition_test.test_is_call_chain_question_with_entry_point_keyword()
        recognition_test.test_is_call_chain_question_with_method_call_keyword()
        recognition_test.test_is_call_chain_question_with_code_path_keyword()
        
        # 测试非调用链问题
        recognition_test.test_is_not_call_chain_question()
        
        # 测试提示生成
        recognition_test.test_get_non_call_chain_hint()
        recognition_test.test_get_call_chain_mvp_hint()
        
        # 测试增强的模糊问题识别
        recognition_test.test_fuzzy_question_recognition()
        recognition_test.test_strong_keyword_single_match()
        
        print("\n" + "=" * 60)
        print("手动测试：状态流转")
        print("=" * 60)
        
        flow_test = TestCallChainStatusFlow()
        flow_test.test_expected_status_flow()
        
        print("\n" + "=" * 60)
        print("所有手动测试完成！")
        print("=" * 60)
        print("\n注意：完整测试请使用 pytest 运行")
        print("命令: pytest src/backend/tests/test_call_chain_api.py -v")
    
    asyncio.run(run_manual_tests())
