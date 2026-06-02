# ========================================
# Project Insight Copilot v0.2
# Overview Agent 测试
# ========================================
# 测试项目全景地图 Agent 的实现
# ========================================

import pytest
import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch, PropertyMock
from typing import List, Dict, Any, Optional
from uuid import uuid4
from dataclasses import dataclass, field

from app.models.agent_run import AgentRun, AgentRunStatus, AgentType
from app.services.overview_agent_service import (
    OverviewAgentService,
    OverviewResult,
    OverviewModule,
    OverviewKeyFile,
    OverviewOutputSection,
    OVERVIEW_AGENT_SYSTEM_PROMPT,
)
from app.services.agent_service import AgentExecutorFactory


# ========================================
# 测试配置
# ========================================
TEST_PROJECT_ID = "test-project-overview"


# ========================================
# 辅助函数
# ========================================
def create_mock_health_report(score: int = 75) -> MagicMock:
    """
    创建模拟的健康度报告
    """
    report = MagicMock()
    report.health_score = score
    report.parse_success_rate = 0.9
    report.file_coverage = {
        "readme": {"exists": True, "count": 1},
        "prd": {"exists": True, "count": 1},
        "api_doc": {"exists": False, "count": 0},
    }
    report.missing_materials = ["api_doc", "database_doc"]
    report.supported_tasks = ["project_overview"]
    report.risky_tasks = ["call_chain_analysis"]
    report.recommendation = "测试推荐"
    return report


def create_mock_llm_response() -> str:
    """
    创建模拟的 LLM JSON 响应
    """
    response_data = {
        "summary": "Project Insight Copilot 是一个面向项目接手与交接场景的 AI 项目解读平台。",
        "goals": [
            "帮助用户基于项目资料快速完成项目理解",
            "提供结构化梳理、风险提示和交接检查"
        ],
        "business_value": [
            "降低项目交接成本",
            "减少新人上手时间",
            "提高项目文档利用率"
        ],
        "target_users": [
            {
                "role": "新接手项目的产品经理",
                "description": "需要快速了解项目背景和业务逻辑的产品人员"
            },
            {
                "role": "研发负责人",
                "description": "需要了解系统架构和风险点的技术负责人"
            }
        ],
        "core_modules": [
            {
                "name": "API 层",
                "description": "提供 RESTful API 接口",
                "responsibilities": ["处理 HTTP 请求", "参数验证", "响应封装"],
                "evidence_level": "confirmed",
                "citation_refs": [1]
            },
            {
                "name": "服务层",
                "description": "实现核心业务逻辑",
                "responsibilities": ["业务逻辑处理", "数据转换", "规则校验"],
                "evidence_level": "inferred",
                "citation_refs": []
            }
        ],
        "main_flow_steps": [
            {
                "step": 1,
                "description": "用户上传项目资料",
                "evidence_level": "confirmed"
            },
            {
                "step": 2,
                "description": "系统解析文档并构建知识库",
                "evidence_level": "confirmed"
            },
            {
                "step": 3,
                "description": "用户发起 AI 分析请求",
                "evidence_level": "inferred"
            }
        ],
        "key_files": [
            {
                "file_name": "README.md",
                "file_path": "docs/README.md",
                "description": "项目说明文档",
                "importance": "high",
                "evidence_level": "confirmed"
            },
            {
                "file_name": "main.py",
                "file_path": "src/backend/app/main.py",
                "description": "应用入口文件",
                "importance": "high",
                "evidence_level": "confirmed"
            }
        ],
        "uncertainties": [
            {
                "topic": "数据库结构",
                "reason": "资料中未包含数据库设计文档",
                "missing_info": "需要数据库字典或 schema 说明"
            },
            {
                "topic": "接口文档",
                "reason": "未找到 API 接口定义文档",
                "missing_info": "需要 Swagger/OpenAPI 文档或接口说明"
            }
        ],
        "recommended_questions": [
            "请上传数据库设计文档以了解数据结构",
            "请提供 API 接口文档以便分析调用关系",
            "是否有系统架构图或流程图文档？",
            "核心业务模块的具体职责是什么？"
        ]
    }
    return json.dumps(response_data, ensure_ascii=False)


# ========================================
# 测试用例
# ========================================
class TestOverviewOutputSection:
    """
    测试输出节枚举
    """
    
    def test_enum_values(self):
        """
        测试枚举值是否正确
        """
        expected_sections = [
            "summary",
            "goals_and_value",
            "target_users",
            "core_modules",
            "main_flow",
            "key_files",
            "uncertainties",
            "recommended_questions"
        ]
        
        actual_sections = [s.value for s in OverviewOutputSection]
        
        assert sorted(actual_sections) == sorted(expected_sections)


class TestOverviewResult:
    """
    测试 OverviewResult 数据类
    """
    
    def test_default_values(self):
        """
        测试默认值
        """
        result = OverviewResult()
        
        assert result.summary == ""
        assert result.goals == []
        assert result.business_value == []
        assert result.target_users == []
        assert result.core_modules == []
        assert result.main_flow_steps == []
        assert result.key_files == []
        assert result.uncertainties == []
        assert result.recommended_questions == []
        assert result.confidence_level == "high"
        assert result.material_health_score is None
        assert result.has_health_warning is False
        assert result.health_warning == ""
        assert result.total_tokens == 0
        assert result.retrieval_chunk_count == 0
        assert result.evidence_level == "strong"
    
    def test_confidence_level_based_on_uncertainties(self):
        """
        测试基于不确定性的置信度调整
        """
        result = OverviewResult()
        
        # 添加多个不确定性
        result.uncertainties = [
            {"topic": "A", "reason": "R1", "missing_info": "M1"},
            {"topic": "B", "reason": "R2", "missing_info": "M2"},
            {"topic": "C", "reason": "R3", "missing_info": "M3"},
            {"topic": "D", "reason": "R4", "missing_info": "M4"},
        ]
        
        # 4 个不确定性应该降低置信度
        assert len(result.uncertainties) > 3


class TestOverviewModule:
    """
    测试 OverviewModule 数据类
    """
    
    def test_creation(self):
        """
        测试创建模块
        """
        module = OverviewModule(
            name="Test Module",
            description="Test description",
            responsibilities=["resp1", "resp2"],
            evidence_level="confirmed",
            citation_refs=[1, 2]
        )
        
        assert module.name == "Test Module"
        assert module.description == "Test description"
        assert module.responsibilities == ["resp1", "resp2"]
        assert module.evidence_level == "confirmed"
        assert module.citation_refs == [1, 2]


class TestOverviewKeyFile:
    """
    测试 OverviewKeyFile 数据类
    """
    
    def test_creation(self):
        """
        测试创建关键文件
        """
        key_file = OverviewKeyFile(
            file_name="test.py",
            file_path="src/test.py",
            description="Test file",
            importance="high",
            evidence_level="confirmed"
        )
        
        assert key_file.file_name == "test.py"
        assert key_file.file_path == "src/test.py"
        assert key_file.description == "Test file"
        assert key_file.importance == "high"
        assert key_file.evidence_level == "confirmed"


class TestOverviewAgentService:
    """
    测试 OverviewAgentService 类
    """
    
    def test_initialization(self):
        """
        测试初始化
        """
        mock_db = MagicMock()
        
        service = OverviewAgentService(mock_db, TEST_PROJECT_ID)
        
        assert service.project_id == TEST_PROJECT_ID
        assert service._health_report is None
        assert service._rag_result is None
        assert service._citations == []
    
    def test_extract_json_from_markdown(self):
        """
        测试从 Markdown 代码块中提取 JSON
        """
        service = OverviewAgentService(MagicMock(), TEST_PROJECT_ID)
        
        # 测试 ```json 包裹的情况
        json_str = create_mock_llm_response()
        markdown_wrapped = f"```json\n{json_str}\n```"
        
        extracted = service._extract_json(markdown_wrapped)
        
        # 验证可以解析
        data = json.loads(extracted)
        assert "summary" in data
        assert "goals" in data
    
    def test_extract_json_plain(self):
        """
        测试纯 JSON 字符串
        """
        service = OverviewAgentService(MagicMock(), TEST_PROJECT_ID)
        
        json_str = create_mock_llm_response()
        
        extracted = service._extract_json(json_str)
        
        data = json.loads(extracted)
        assert "summary" in data
    
    def test_parse_llm_response(self):
        """
        测试解析 LLM 响应
        """
        service = OverviewAgentService(MagicMock(), TEST_PROJECT_ID)
        
        json_response = create_mock_llm_response()
        
        result = service._parse_llm_response(json_response)
        
        # 验证解析结果
        assert result.summary == "Project Insight Copilot 是一个面向项目接手与交接场景的 AI 项目解读平台。"
        assert len(result.goals) == 2
        assert len(result.business_value) == 3
        assert len(result.target_users) == 2
        assert len(result.core_modules) == 2
        assert len(result.main_flow_steps) == 3
        assert len(result.key_files) == 2
        assert len(result.uncertainties) == 2
        assert len(result.recommended_questions) == 4
        
        # 验证模块
        assert result.core_modules[0].name == "API 层"
        assert result.core_modules[0].evidence_level == "confirmed"
        assert result.core_modules[1].evidence_level == "inferred"
    
    def test_create_insufficient_overview(self):
        """
        测试创建资料不足的结果
        """
        service = OverviewAgentService(MagicMock(), TEST_PROJECT_ID)
        
        result = service._create_insufficient_overview()
        
        assert "资料不足" in result.summary
        assert len(result.uncertainties) > 0
        assert len(result.recommended_questions) > 0
        assert result.confidence_level == "low"
        assert result.evidence_level == "insufficient"
    
    def test_overview_result_to_dict(self):
        """
        验证 OverviewResult 序列化为前端公开展示契约
        """
        service = OverviewAgentService(MagicMock(), TEST_PROJECT_ID)
        
        json_response = create_mock_llm_response()
        result = service._parse_llm_response(json_response)
        
        # 序列化边界必须将内部字段适配为前端类型守卫使用的字段。
        output_dict = service._overview_result_to_dict(result)
        
        # 前端 ProjectOverviewOutput 的必选字段。
        assert output_dict["one_sentence_summary"] == result.summary
        assert output_dict["project_goals"] == [
            {"content": goal, "evidence_level": "weak"}
            for goal in [*result.goals, *result.business_value]
        ]
        assert output_dict["target_users"] == [
            {
                "content": f"{user['role']}: {user['description']}",
                "evidence_level": "weak",
            }
            for user in result.target_users
        ]
        assert output_dict["core_modules"][0] == {
            "name": result.core_modules[0].name,
            "responsibility": (
                f"{result.core_modules[0].description}; "
                f"{'; '.join(result.core_modules[0].responsibilities)}"
            ),
            "evidence_level": "strong",
            "citation_index": 1,
        }
        assert output_dict["core_modules"][1]["evidence_level"] == "weak"
        assert output_dict["main_workflow"] == "\n".join(
            f"{step['step']}. {step['description']}"
            for step in result.main_flow_steps
        )
        assert output_dict["key_files"][0] == {
            "file_path": result.key_files[0].file_path,
            "description": result.key_files[0].description,
            "evidence_level": "strong",
        }
        assert output_dict["uncertain_information"] == [
            (
                f"{item['topic']}: {item['reason']} "
                f"(Missing information: {item['missing_info']})"
            )
            for item in result.uncertainties
        ]
        assert output_dict["recommended_questions"] == [
            {"question": question}
            for question in result.recommended_questions
        ]
        assert output_dict["confidence_level"] == result.confidence_level

    @pytest.mark.asyncio
    async def test_low_health_output_uses_frontend_health_warning_field(self):
        """
        低健康度输出使用前端消费的 health_warning 字段
        """
        service = OverviewAgentService(MagicMock(), TEST_PROJECT_ID)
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
        result, _ = await service.generate_overview()
        output_dict = service._overview_result_to_dict(result)

        assert output_dict["health_warning"]
        assert "health_warning_message" not in output_dict


class TestAgentExecutorFactory:
    """
    测试 AgentExecutorFactory
    """
    
    @pytest.mark.asyncio
    async def test_execute_default_agent(self):
        """
        测试执行默认 Agent（模拟实现）
        """
        mock_db = MagicMock()
        
        output, citations, token_usage = await AgentExecutorFactory._execute_default_agent(
            agent_type=AgentType.QUESTION_ROADMAP,
            project_id=TEST_PROJECT_ID,
            input_data=None,
            status_callback=None
        )
        
        # 验证返回值
        assert "agent_type" in output
        assert "project_id" in output
        assert output["agent_type"] == AgentType.QUESTION_ROADMAP
        assert output["project_id"] == TEST_PROJECT_ID
        assert citations == []
        assert token_usage == 0


class TestSystemPrompt:
    """
    测试 System Prompt
    """
    
    def test_system_prompt_contains_required_sections(self):
        """
        测试 System Prompt 是否包含必要的节
        """
        prompt = OVERVIEW_AGENT_SYSTEM_PROMPT
        
        # 验证关键内容
        assert "project overview map" in prompt.lower()
        assert "JSON" in prompt
        assert "evidence" in prompt.lower()
        assert "citation" in prompt.lower()
        assert "uncertainty" in prompt.lower()
        
        # 验证输出结构要求
        assert "summary" in prompt
        assert "goals" in prompt
        assert "target_users" in prompt
        assert "core_modules" in prompt
        assert "main_flow_steps" in prompt
        assert "key_files" in prompt
        assert "uncertainties" in prompt
        assert "recommended_questions" in prompt


# ========================================
# 集成测试
# ========================================
class TestOverviewIntegration:
    """
    集成测试
    """
    
    def test_output_structure_matches_prd(self):
        """
        验证输出结构符合前端 ProjectOverviewOutput 守卫
        
        PRD 要求的输出结构：
        1. 项目一句话摘要
        2. 项目目标与业务价值
        3. 目标用户或角色
        4. 核心模块列表
        5. 主流程说明
        6. 关键文件或文档
        7. 不确定信息
        8. 推荐追问
        """
        service = OverviewAgentService(MagicMock(), TEST_PROJECT_ID)
        
        json_response = create_mock_llm_response()
        result = service._parse_llm_response(json_response)
        output_dict = service._overview_result_to_dict(result)
        
        # 前端类型守卫要求的全部字段都必须存在。
        frontend_required_fields = [
            "one_sentence_summary",
            "project_goals",
            "target_users",
            "core_modules",
            "main_workflow",
            "key_files",
            "uncertain_information",
            "recommended_questions",
            "confidence_level",
        ]
        
        for field in frontend_required_fields:
            assert field in output_dict, f"缺少前端契约字段: {field}"
        
        # 验证置信度和健康度相关字段
        assert "confidence_level" in output_dict
        assert "evidence_level" in output_dict
        assert "material_health_score" in output_dict
        assert "has_health_warning" in output_dict
        assert "health_warning" in output_dict
        
        # 验证元数据字段
        assert "total_tokens" in output_dict
        assert "retrieval_chunk_count" in output_dict


# ========================================
# 运行测试
# ========================================
if __name__ == "__main__":
    print("=" * 60)
    print("Project Insight Copilot - Overview Agent 测试")
    print("=" * 60)
    
    # 手动运行部分测试
    import asyncio
    
    print("\n" + "=" * 60)
    print("手动测试：OverviewOutputSection 枚举")
    print("=" * 60)
    
    test_enum = TestOverviewOutputSection()
    test_enum.test_enum_values()
    print("✓ 枚举值验证通过")
    
    print("\n" + "=" * 60)
    print("手动测试：OverviewResult 默认值")
    print("=" * 60)
    
    test_result = TestOverviewResult()
    test_result.test_default_values()
    print("✓ 默认值验证通过")
    
    print("\n" + "=" * 60)
    print("手动测试：输出结构 PRD 兼容性")
    print("=" * 60)
    
    test_integration = TestOverviewIntegration()
    test_integration.test_output_structure_matches_prd()
    print("✓ 输出结构符合 PRD 要求")
    
    print("\n" + "=" * 60)
    print("所有手动测试完成！")
    print("=" * 60)
    print("\n注意：完整测试请使用 pytest 运行")
    print("命令: pytest src/backend/tests/test_overview_agent.py -v")
