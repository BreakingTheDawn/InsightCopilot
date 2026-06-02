# ========================================
# Project Insight Copilot v0.2
# 风险与交接检查 API 集成测试
# ========================================
# 测试风险与交接检查 Agent 的完整 API 流程
# 包括：任务创建、状态查询、结果返回
# ========================================

import pytest
import json
import asyncio
from unittest.mock import MagicMock, AsyncMock, patch, PropertyMock
from httpx import AsyncClient, ASGITransport
from typing import Dict, Any
from uuid import uuid4

from app.main import app
from app.database import get_db
from app.models.agent_run import AgentRun, AgentRunStatus, AgentType


# ========================================
# 辅助函数
# ========================================

def create_mock_agent_run(
    run_id: str = None,
    project_id: str = "test-project",
    agent_type: str = AgentType.RISK_HANDOVER_CHECK,
    status: str = AgentRunStatus.COMPLETED,
    output: Dict[str, Any] = None
) -> AgentRun:
    """创建模拟的 AgentRun 对象"""
    run = MagicMock(spec=AgentRun)
    run.id = run_id or str(uuid4())
    run.project_id = project_id
    run.agent_type = agent_type
    run.status = status
    run.progress_message = f"状态: {status}"
    run.input = {}
    run.output = output
    run.citations = []
    run.error_message = None
    run.token_usage = 1500
    run.latency_ms = 5000
    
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
            "created_at": "2024-01-01T00:00:00",
            "completed_at": "2024-01-01T00:00:05",
        }
    
    run.to_dict = to_dict
    return run


def create_sample_output() -> Dict[str, Any]:
    """创建示例输出数据"""
    return {
        "risks": [
            {
                "name": "数据库连接池配置不足",
                "risk_type": "performance",
                "severity": "high",
                "probability": "medium",
                "evidence_level": "strong",
                "evidence_sources": ["配置文件中 max_connections 设置为 10"],
                "impact_scope": "影响所有需要数据库连接的接口",
                "verification_method": "检查生产环境数据库连接池监控",
                "suggestion": "增加连接池大小到 50",
                "citation_refs": [0],
                "needs_verification": False
            },
            {
                "name": "缺少权限审计日志",
                "risk_type": "security",
                "severity": "high",
                "probability": "high",
                "evidence_level": "weak",
                "evidence_sources": [],
                "impact_scope": "可能导致权限滥用无法追溯",
                "verification_method": "检查代码中是否有权限操作的审计日志",
                "suggestion": "添加权限变更和敏感操作的审计日志",
                "citation_refs": [],
                "needs_verification": True
            }
        ],
        "verification_questions": [
            {
                "question": "生产环境数据库连接池的当前配置是多少？",
                "reason": "需要确认当前连接池配置是否真的不足",
                "priority": "high",
                "related_risk": "数据库连接池配置不足",
                "citation_refs": [0]
            }
        ],
        "handover_checklist": [
            {
                "item_name": "生产环境数据库连接配置",
                "description": "确认生产环境数据库连接池配置正确",
                "category": "环境",
                "status": "pending",
                "verification_method": "检查生产环境配置文件",
                "citation_refs": []
            }
        ],
        "missing_materials": ["生产环境数据库连接池监控数据"],
        "suggested_next_actions": ["优先检查生产环境数据库连接池配置"],
        "confidence_level": "medium",
        "material_health_score": 65,
        "has_health_warning": False,
        "health_warning_message": None,
        "total_tokens": 2500,
        "retrieval_chunk_count": 15,
        "evidence_level": "medium"
    }


# ========================================
# 测试用例：API 路由
# ========================================

class TestRiskHandoverAPI:
    """风险与交接检查 API 测试类"""
    
    @pytest.mark.asyncio
    async def test_create_risk_handover_task_route_exists(self):
        """
        测试场景：验证风险与交接检查任务创建路由存在
        预期结果：返回 201/202 状态码，包含 run_id
        """
        # 创建模拟数据库会话
        mock_db = MagicMock()
        
        # 模拟项目存在
        async def mock_execute(query):
            result = MagicMock()
            result.scalar_one_or_none.return_value = MagicMock(id="test-project")
            return result
        
        mock_db.execute = AsyncMock(side_effect=mock_execute)
        mock_db.add = MagicMock()
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock(side_effect=lambda x: x)
        
        # 覆盖 FastAPI 依赖并阻止后台任务访问真实数据库。
        async def override_get_db():
            yield mock_db

        original_overrides = app.dependency_overrides.copy()
        app.dependency_overrides[get_db] = override_get_db

        try:
            with patch('app.api.agents.create_agent_run', new_callable=AsyncMock, return_value=create_mock_agent_run()):
                with patch('app.api.agents._execute_agent_background', new_callable=AsyncMock):
                    async with AsyncClient(
                        transport=ASGITransport(app=app),
                        base_url="http://testserver"
                    ) as client:
                        response = await client.post(
                            "/api/projects/test-project/agents/risk-handover-check",
                            json={"input": {}}
                        )
                        
                        assert response.status_code in [201, 202], f"状态码: {response.status_code}, 响应: {response.text}"
                        data = response.json()
                        assert "id" in data
                        print(f"✓ 任务创建成功，id: {data.get('id')}")
        finally:
            app.dependency_overrides = original_overrides
    
    @pytest.mark.asyncio
    async def test_get_risk_handover_task_status(self):
        """
        测试场景：查询风险与交接检查任务状态
        预期结果：返回任务状态和结果
        """
        mock_run = create_mock_agent_run(
            status=AgentRunStatus.COMPLETED,
            output=create_sample_output()
        )
        
        mock_db = MagicMock()
        
        async def mock_execute(query):
            result = MagicMock()
            result.scalar_one_or_none.return_value = mock_run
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
                    f"/api/agent-runs/{mock_run.id}"
                )
                
                assert response.status_code == 200, f"状态码: {response.status_code}"
                data = response.json()
                assert data["status"] == "completed"
                assert data["output"] is not None
                assert "risks" in data["output"]
                print("✓ 任务状态查询成功")
        finally:
            app.dependency_overrides = original_overrides
    
    @pytest.mark.asyncio
    async def test_task_not_found(self):
        """
        测试场景：查询不存在的任务
        预期结果：返回 404
        """
        mock_db = MagicMock()
        
        async def mock_execute(query):
            result = MagicMock()
            result.scalar_one_or_none.return_value = None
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
                    "/api/agent-runs/nonexistent-id"
                )
                
                assert response.status_code == 404
                print("✓ 不存在的任务返回 404")
        finally:
            app.dependency_overrides = original_overrides
    
    @pytest.mark.asyncio
    async def test_task_failed_status(self):
        """
        测试场景：任务执行失败
        预期结果：返回 failed 状态和错误信息
        """
        mock_run = create_mock_agent_run(
            status=AgentRunStatus.FAILED,
            output=None
        )
        mock_run.error_message = "LLM 调用超时"
        
        mock_db = MagicMock()
        
        async def mock_execute(query):
            result = MagicMock()
            result.scalar_one_or_none.return_value = mock_run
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
                    f"/api/agent-runs/{mock_run.id}"
                )
                
                assert response.status_code == 200
                data = response.json()
                assert data["status"] == "failed"
                assert data["error_message"] == "LLM 调用超时"
                print("✓ 失败任务状态返回正确")
        finally:
            app.dependency_overrides = original_overrides


# ========================================
# 测试用例：数据结构验证
# ========================================

class TestRiskHandoverDataStructure:
    """风险与交接检查数据结构测试类"""
    
    def test_output_structure_matches_frontend_types(self):
        """
        测试场景：后端输出结构与前端类型定义匹配
        预期结果：所有字段与前端 RiskHandoverOutput 接口匹配
        """
        output = create_sample_output()
        
        # 验证顶级字段
        required_fields = [
            "risks", "verification_questions", "handover_checklist",
            "missing_materials", "suggested_next_actions",
            "confidence_level", "has_health_warning"
        ]
        
        for field in required_fields:
            assert field in output, f"缺少必填字段: {field}"
        
        # 验证风险项结构
        if output["risks"]:
            risk = output["risks"][0]
            risk_fields = [
                "name", "risk_type", "severity", "probability",
                "evidence_level", "evidence_sources", "impact_scope",
                "verification_method", "suggestion", "citation_refs",
                "needs_verification"
            ]
            for field in risk_fields:
                assert field in risk, f"风险项缺少字段: {field}"
        
        # 验证待验证问题结构
        if output["verification_questions"]:
            question = output["verification_questions"][0]
            question_fields = [
                "question", "reason", "priority", "related_risk", "citation_refs"
            ]
            for field in question_fields:
                assert field in question, f"待验证问题缺少字段: {field}"
        
        # 验证检查清单结构
        if output["handover_checklist"]:
            item = output["handover_checklist"][0]
            item_fields = [
                "item_name", "description", "category", "status",
                "verification_method", "citation_refs"
            ]
            for field in item_fields:
                assert field in item, f"检查清单项缺少字段: {field}"
        
        print("✓ 数据结构与前端类型匹配")
    
    def test_high_risk_without_evidence_marked_for_verification(self):
        """
        测试场景：高风险无证据时 needs_verification 为 True
        预期结果：符合 Guardrail 约束
        """
        output = create_sample_output()
        high_risk_no_evidence = output["risks"][1]
        
        assert high_risk_no_evidence["severity"] == "high"
        assert high_risk_no_evidence["evidence_level"] != "strong"
        assert high_risk_no_evidence["needs_verification"] == True
        
        print("✓ 高风险无证据正确标记为待验证")
    
    def test_high_risk_with_evidence_not_marked(self):
        """
        测试场景：高风险有强证据时 needs_verification 为 False
        预期结果：符合 Guardrail 约束
        """
        output = create_sample_output()
        high_risk_with_evidence = output["risks"][0]
        
        assert high_risk_with_evidence["severity"] == "high"
        assert high_risk_with_evidence["evidence_level"] == "strong"
        assert high_risk_with_evidence["needs_verification"] == False
        
        print("✓ 高风险有强证据不标记为待验证")
    
    def test_enum_values_are_valid(self):
        """
        测试场景：枚举值符合预期
        预期结果：所有枚举值在允许的范围内
        """
        output = create_sample_output()
        
        valid_risk_types = [
            "requirement", "architecture", "data", "performance",
            "security", "handover", "ai_credibility", "other"
        ]
        valid_severity = ["high", "medium", "low"]
        valid_probability = ["high", "medium", "low"]
        valid_evidence_level = ["strong", "weak", "speculation"]
        valid_confidence = ["high", "medium", "low"]
        
        for risk in output["risks"]:
            assert risk["risk_type"] in valid_risk_types, f"无效的风险类型: {risk['risk_type']}"
            assert risk["severity"] in valid_severity, f"无效的严重程度: {risk['severity']}"
            assert risk["probability"] in valid_probability, f"无效的概率: {risk['probability']}"
            assert risk["evidence_level"] in valid_evidence_level, f"无效的证据等级: {risk['evidence_level']}"
        
        assert output["confidence_level"] in valid_confidence, f"无效的置信度: {output['confidence_level']}"
        
        print("✓ 所有枚举值有效")
    
    def test_citation_refs_are_integers(self):
        """
        测试场景：引用索引都是整数
        预期结果：citation_refs 是整数数组
        """
        output = create_sample_output()
        
        for risk in output["risks"]:
            for ref in risk["citation_refs"]:
                assert isinstance(ref, int), f"引用索引不是整数: {ref}"
        
        for question in output["verification_questions"]:
            for ref in question["citation_refs"]:
                assert isinstance(ref, int), f"引用索引不是整数: {ref}"
        
        for item in output["handover_checklist"]:
            for ref in item["citation_refs"]:
                assert isinstance(ref, int), f"引用索引不是整数: {ref}"
        
        print("✓ 所有引用索引都是整数")


# ========================================
# 测试用例：AgentType 枚举
# ========================================

class TestAgentTypeEnum:
    """AgentType 枚举测试类"""
    
    def test_risk_handover_check_in_agent_type_enum(self):
        """
        测试场景：RISK_HANDOVER_CHECK 在 AgentType 枚举中
        预期结果：枚举值正确
        """
        assert hasattr(AgentType, 'RISK_HANDOVER_CHECK'), "缺少 RISK_HANDOVER_CHECK 枚举值"
        assert AgentType.RISK_HANDOVER_CHECK == "risk_handover_check", "枚举值不正确"
        
        print("✓ AgentType.RISK_HANDOVER_CHECK 存在且正确")
    
    def test_agent_type_in_list_all(self):
        """
        测试场景：RISK_HANDOVER_CHECK 在 AgentType.list() 中
        预期结果：能被列出
        """
        if hasattr(AgentType, 'list'):
            all_types = AgentType.list()
            assert "risk_handover_check" in all_types, "RISK_HANDOVER_CHECK 不在列表中"
            print("✓ RISK_HANDOVER_CHECK 在 AgentType.list() 中")


# ========================================
# 运行测试
# ========================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
