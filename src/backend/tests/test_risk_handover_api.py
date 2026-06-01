# ========================================
# Project Insight Copilot v0.2
# 风险与交接检查 API 测试
# ========================================
# 测试风险与交接检查 Agent 的 API 端点和数据结构
# ========================================

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from httpx import AsyncClient, ASGITransport
from typing import Dict, Any, Optional
from uuid import uuid4

from app.main import app
from app.database import get_db
from app.models.project import Project
from app.models.agent_run import AgentRun, AgentRunStatus, AgentType
from app.services.risk_handover_agent_service import (
    RiskHandoverAgentService,
    RiskType,
    SeverityLevel,
    ProbabilityLevel,
    RiskEvidenceLevel,
    ChecklistItemStatus,
)


# ========================================
# 测试配置
# ========================================
TEST_PROJECT_ID = "test-project-risk-handover"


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
    agent_type: str = AgentType.RISK_HANDOVER_CHECK,
    status: str = AgentRunStatus.PENDING,
    output: Optional[Dict[str, Any]] = None,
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
    run.input = {}
    run.output = output
    run.citations = []
    run.error_message = None
    run.token_usage = 0
    run.latency_ms = None
    run.created_at = None
    run.completed_at = None
    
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
        }
    
    run.to_dict = to_dict
    return run


def create_sample_risk_output() -> Dict[str, Any]:
    """
    创建示例风险输出数据（符合前端类型定义）
    """
    return {
        "risks": [
            {
                "name": "数据库连接池配置不足",
                "risk_type": RiskType.PERFORMANCE.value,
                "severity": SeverityLevel.HIGH.value,
                "probability": ProbabilityLevel.MEDIUM.value,
                "evidence_level": RiskEvidenceLevel.STRONG.value,
                "evidence_sources": [
                    "配置文件中 max_connections 设置为 10，低于建议值",
                    "生产环境监控显示连接池经常耗尽"
                ],
                "impact_scope": "影响所有需要数据库连接的接口",
                "verification_method": "检查生产环境数据库连接池监控，调整 max_connections 配置",
                "suggestion": "增加连接池大小到 50，添加连接池监控告警",
                "citation_refs": [0, 1],
                "needs_verification": False
            },
            {
                "name": "缺少权限审计日志",
                "risk_type": RiskType.SECURITY.value,
                "severity": SeverityLevel.HIGH.value,
                "probability": ProbabilityLevel.HIGH.value,
                "evidence_level": RiskEvidenceLevel.WEAK.value,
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
                "status": ChecklistItemStatus.PENDING.value,
                "verification_method": "检查生产环境配置文件",
                "citation_refs": []
            },
            {
                "item_name": "权限审计日志",
                "description": "确认权限操作有完整的审计日志",
                "category": "权限",
                "status": ChecklistItemStatus.NEEDS_VERIFICATION.value,
                "verification_method": "检查代码和生产环境日志",
                "citation_refs": []
            }
        ],
        "missing_materials": [
            "生产环境数据库连接池监控数据",
            "权限审计日志实现代码"
        ],
        "suggested_next_actions": [
            "优先检查生产环境数据库连接池配置",
            "补充权限审计日志实现",
            "验证高风险项的证据"
        ],
        "confidence_level": "medium",
        "material_health_score": 65,
        "has_health_warning": True,
        "health_warning_message": "部分高风险项缺少强证据，建议补充验证",
        "total_tokens": 2500,
        "retrieval_chunk_count": 15,
        "evidence_level": "medium"
    }


# ========================================
# 测试用例
# ========================================

class TestRiskHandoverAPI:
    """
    风险与交接检查 API 测试类
    """
    
    # ========================================
    # 测试 API 路由存在性
    # ========================================
    
    @pytest.mark.asyncio
    async def test_risk_handover_route_exists(self):
        """
        测试场景：验证风险与交接检查 API 路由存在
        
        预期结果：
        - API 路由已注册
        - 可以正常接收请求
        """
        # 创建模拟数据库会话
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
        
        # 覆盖数据库依赖
        async def override_get_db():
            yield mock_db
        
        app.dependency_overrides[get_db] = override_get_db
        
        try:
            mock_run = create_mock_agent_run()
            with patch("app.api.agents.create_agent_run", new_callable=AsyncMock, return_value=mock_run):
                with patch("app.api.agents._execute_agent_background", new_callable=AsyncMock):
                    async with AsyncClient(
                        transport=ASGITransport(app=app),
                        base_url="http://testserver"
                    ) as client:
                        # 调用 API（使用便捷路由）
                        response = await client.post(
                            f"/api/projects/{TEST_PROJECT_ID}/agents/risk-handover-check",
                            json={"input": {}}
                        )

                        # 验证响应状态码（应该是 201 或 202）
                        assert response.status_code in [201, 202], f"预期 201/202，实际 {response.status_code}: {response.text}"

                        # 验证响应包含必要字段
                        data = response.json()
                        assert data["id"] == mock_run.id, "响应应包含任务 id"
                        assert "status" in data, "响应应包含 status"
                        print(f"✓ API 路由测试通过，id: {data.get('id')}")
                
        finally:
            # 恢复原始依赖
            if get_db in app.dependency_overrides:
                del app.dependency_overrides[get_db]
    
    # ========================================
    # 测试 AgentType 枚举包含 RISK_HANDOVER_CHECK
    # ========================================
    
    def test_agent_type_contains_risk_handover(self):
        """
        测试场景：验证 AgentType 枚举包含 RISK_HANDOVER_CHECK
        
        预期结果：
        - AgentType.RISK_HANDOVER_CHECK 存在
        """
        assert hasattr(AgentType, 'RISK_HANDOVER_CHECK'), "AgentType 应包含 RISK_HANDOVER_CHECK"
        assert AgentType.RISK_HANDOVER_CHECK == "risk_handover_check", "RISK_HANDOVER_CHECK 值应为 'risk_handover_check'"
        print("✓ AgentType 枚举测试通过")
    
    # ========================================
    # 测试数据结构验证
    # ========================================
    
    def test_sample_output_structure(self):
        """
        测试场景：验证示例输出数据结构符合预期
        
        预期结果：
        - 所有必选字段存在
        - 字段类型正确
        """
        output = create_sample_risk_output()
        
        # 验证顶级字段
        assert "risks" in output, "应包含 risks 字段"
        assert "verification_questions" in output, "应包含 verification_questions 字段"
        assert "handover_checklist" in output, "应包含 handover_checklist 字段"
        assert "missing_materials" in output, "应包含 missing_materials 字段"
        assert "suggested_next_actions" in output, "应包含 suggested_next_actions 字段"
        assert "confidence_level" in output, "应包含 confidence_level 字段"
        assert "has_health_warning" in output, "应包含 has_health_warning 字段"
        
        # 验证风险项结构
        assert len(output["risks"]) > 0, "至少应有一个风险项"
        risk = output["risks"][0]
        assert "name" in risk, "风险项应包含 name 字段"
        assert "risk_type" in risk, "风险项应包含 risk_type 字段"
        assert "severity" in risk, "风险项应包含 severity 字段"
        assert "probability" in risk, "风险项应包含 probability 字段"
        assert "evidence_level" in risk, "风险项应包含 evidence_level 字段"
        assert "evidence_sources" in risk, "风险项应包含 evidence_sources 字段"
        assert "impact_scope" in risk, "风险项应包含 impact_scope 字段"
        assert "verification_method" in risk, "风险项应包含 verification_method 字段"
        assert "suggestion" in risk, "风险项应包含 suggestion 字段"
        assert "citation_refs" in risk, "风险项应包含 citation_refs 字段"
        assert "needs_verification" in risk, "风险项应包含 needs_verification 字段"
        
        # 验证高风险无证据时 needs_verification 为 True
        high_risk_no_evidence = output["risks"][1]
        assert high_risk_no_evidence["severity"] == "high", "应为高风险"
        assert len(high_risk_no_evidence["evidence_sources"]) == 0, "应无证据"
        assert high_risk_no_evidence["needs_verification"] == True, "高风险无证据时 needs_verification 应为 True"
        
        print("✓ 数据结构测试通过")
    
    # ========================================
    # 测试枚举值
    # ========================================
    
    def test_enum_values(self):
        """
        测试场景：验证所有枚举值正确
        
        预期结果：
        - RiskType 包含所有预期类型
        - SeverityLevel 包含 high/medium/low
        - ProbabilityLevel 包含 high/medium/low
        - RiskEvidenceLevel 包含 strong/weak/speculation
        """
        # RiskType
        assert RiskType.REQUIREMENT.value == "requirement"
        assert RiskType.ARCHITECTURE.value == "architecture"
        assert RiskType.DATA.value == "data"
        assert RiskType.PERFORMANCE.value == "performance"
        assert RiskType.SECURITY.value == "security"
        assert RiskType.HANDOVER.value == "handover"
        assert RiskType.AI_CREDIBILITY.value == "ai_credibility"
        assert RiskType.OTHER.value == "other"
        
        # SeverityLevel
        assert SeverityLevel.HIGH.value == "high"
        assert SeverityLevel.MEDIUM.value == "medium"
        assert SeverityLevel.LOW.value == "low"
        
        # ProbabilityLevel
        assert ProbabilityLevel.HIGH.value == "high"
        assert ProbabilityLevel.MEDIUM.value == "medium"
        assert ProbabilityLevel.LOW.value == "low"
        
        # RiskEvidenceLevel
        assert RiskEvidenceLevel.STRONG.value == "strong"
        assert RiskEvidenceLevel.WEAK.value == "weak"
        assert RiskEvidenceLevel.SPECULATION.value == "speculation"
        
        print("✓ 枚举值测试通过")
    
    # ========================================
    # 测试 RiskHandoverAgentService 可实例化
    # ========================================
    
    @pytest.mark.asyncio
    async def test_risk_handover_service_instantiation(self):
        """
        测试场景：验证 RiskHandoverAgentService 可以被实例化
        
        预期结果：
        - 服务可以正常创建
        """
        # 创建模拟依赖
        mock_db = MagicMock()
        
        try:
            # 实例化服务
            service = RiskHandoverAgentService(
                db=mock_db,
                project_id=TEST_PROJECT_ID,
            )
            
            assert service is not None, "服务应成功实例化"
            assert hasattr(service, 'execute'), "服务应包含 execute 方法"
            print("✓ RiskHandoverAgentService 实例化测试通过")
            
        except Exception as e:
            pytest.fail(f"服务实例化失败: {e}")


# ========================================
# 运行测试
# ========================================

if __name__ == "__main__":
    # 运行所有测试
    pytest.main([__file__, "-v", "-s"])
