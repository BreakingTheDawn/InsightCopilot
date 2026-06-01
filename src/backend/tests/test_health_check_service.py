# ========================================
# Project Insight Copilot v0.2
# Health Check Service 测试用例
# ========================================
# 基于 QA 文档中的测试场景编写
# ========================================

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from typing import List, Dict, Any

from app.models.file_asset import FileAsset
from app.models.document_chunk import DocumentChunk
from app.services.health_check_service import (
    HealthCheckService,
    KEY_FILE_TYPES,
    ANALYSIS_TASKS,
    PARSE_SUCCESS_WEIGHT,
    FILE_COVERAGE_WEIGHT,
    CONTENT_STRUCTURE_WEIGHT,
    STRUCTURE_KEYWORDS
)


# ========================================
# 辅助函数：创建模拟 FileAsset
# ========================================
def create_mock_file_asset(
    file_name: str,
    file_type: str = "md",
    parse_status: str = "parsed",
    project_id: str = "test-project-id"
) -> FileAsset:
    """
    创建模拟的 FileAsset 对象
    """
    file = MagicMock(spec=FileAsset)
    file.file_name = file_name
    file.file_type = file_type
    file.parse_status = parse_status
    file.project_id = project_id
    return file


# ========================================
# 辅助函数：创建模拟 DocumentChunk
# ========================================
def create_mock_document_chunk(
    content: str,
    section_title: str = None,
    project_id: str = "test-project-id"
) -> DocumentChunk:
    """
    创建模拟的 DocumentChunk 对象
    """
    chunk = MagicMock(spec=DocumentChunk)
    chunk.content = content
    chunk.section_title = section_title
    chunk.project_id = project_id
    return chunk


# ========================================
# 测试用例 1：只上传一个 README
# QA 文档测试项：
# 只上传一个 README → 健康度较低，提示缺少接口/代码/数据库资料
# ========================================
@pytest.mark.asyncio
async def test_single_readme_file():
    """
    测试场景：只上传一个 README 文件
    
    预期结果：
    - 健康度较低（< 60 分）
    - 提示缺少接口/代码/数据库资料
    - supported_tasks 应该只包含 project_overview（如果有）
    - risky_tasks 包含 basic_module_summary, risk_handover_check, call_chain_analysis
    """
    # 创建模拟数据库会话
    mock_db = MagicMock()
    
    # 创建服务实例
    service = HealthCheckService(mock_db, "test-project")
    
    # 模拟只有一个 README 文件
    mock_files = [
        create_mock_file_asset("README.md", parse_status="parsed")
    ]
    
    # 模拟没有切片（或者切片内容很简单）
    mock_chunks = [
        create_mock_document_chunk(
            content="# 项目介绍\n这是一个测试项目。",
            section_title="项目介绍"
        )
    ]
    
    # 测试 calculate_parse_success_rate
    service._files = mock_files
    parse_rate = await service.calculate_parse_success_rate()
    assert parse_rate == 1.0, "解析成功率应该是 100%"
    
    # 测试 calculate_file_coverage
    file_coverage, missing_materials = await service.calculate_file_coverage()
    
    # 验证文件覆盖度
    assert file_coverage["readme"]["exists"] == True, "README 应该存在"
    assert file_coverage["prd"]["exists"] == False, "PRD 应该不存在"
    assert file_coverage["api_doc"]["exists"] == False, "接口文档应该不存在"
    assert file_coverage["database_doc"]["exists"] == False, "数据库说明应该不存在"
    assert file_coverage["code_file"]["exists"] == False, "代码文件应该不存在"
    
    # 验证缺失资料
    assert "prd" in missing_materials, "应该提示缺少 PRD"
    assert "api_doc" in missing_materials, "应该提示缺少接口文档"
    assert "database_doc" in missing_materials, "应该提示缺少数据库说明"
    assert "code_file" in missing_materials, "应该提示缺少代码文件"
    
    # 测试 calculate_coverage_score
    coverage_score = service.calculate_coverage_score(file_coverage)
    assert coverage_score == 0.2, f"文件覆盖度得分应该是 0.2（1/5），实际是 {coverage_score}"
    
    # 测试内容结构完整度
    service._chunks = mock_chunks
    content_structure = await service.calculate_content_structure()
    
    # 验证内容结构（因为有标题，所以 has_title 应该为 True）
    assert content_structure["has_title"] == True, "应该检测到标题"
    
    # 测试任务适配度
    supported_tasks, risky_tasks = service.analyze_task_suitability(file_coverage)
    
    # project_overview 需要 readme 和 prd，所以不支持
    assert "project_overview" not in supported_tasks, "project_overview 应该不支持（缺少 PRD）"
    assert "basic_module_summary" in risky_tasks, "basic_module_summary 应该是高风险"
    assert "risk_handover_check" in risky_tasks, "risk_handover_check 应该是高风险"
    assert "call_chain_analysis" in risky_tasks, "call_chain_analysis 应该是高风险"
    
    # 测试健康度评分计算
    # 解析成功率：1.0（100%）
    # 文件覆盖度：0.2（1/5）
    # 内容结构：假设只有标题，得分 1/3 ≈ 0.333
    content_structure_score = content_structure["score"]
    health_score = service.calculate_health_score(
        parse_success_rate=1.0,
        coverage_score=0.2,
        content_structure_score=content_structure_score
    )
    
    # 预期评分：(1.0×0.3 + 0.2×0.4 + 0.333×0.3) × 100
    # = (0.3 + 0.08 + 0.1) × 100 = 0.48 × 100 = 48 分
    # 属于"资料不足"区间（40-59）
    assert health_score < 60, f"健康度应该低于 60 分，实际是 {health_score}"
    
    print(f"\n=== 测试用例 1：只上传一个 README ===")
    print(f"解析成功率: {parse_rate * 100:.0f}%")
    print(f"文件覆盖度得分: {coverage_score * 100:.0f}%")
    print(f"内容结构得分: {content_structure_score * 100:.0f}%")
    print(f"健康度评分: {health_score}")
    print(f"缺失资料: {missing_materials}")
    print(f"支持的任务: {supported_tasks}")
    print(f"高风险任务: {risky_tasks}")


# ========================================
# 测试用例 2：上传 README + PRD + 接口文档
# QA 文档测试项：
# 上传 README + PRD + 接口文档 → 健康度中等或较高
# ========================================
@pytest.mark.asyncio
async def test_readme_prd_api_docs():
    """
    测试场景：上传 README + PRD + 接口文档
    
    预期结果：
    - 健康度中等或较高（≥ 60 分）
    - supported_tasks 应该包含 project_overview 和 basic_module_summary
    - risky_tasks 包含 risk_handover_check（缺少代码文件）和 call_chain_analysis
    """
    mock_db = MagicMock()
    service = HealthCheckService(mock_db, "test-project")
    
    # 模拟文件：README + PRD + 接口文档
    mock_files = [
        create_mock_file_asset("README.md", parse_status="parsed"),
        create_mock_file_asset("PRD_v1.0.md", parse_status="parsed"),
        create_mock_file_asset("API_接口文档.md", parse_status="parsed")
    ]
    
    # 模拟切片内容（包含标题、模块、流程）
    mock_chunks = [
        create_mock_document_chunk(
            content="# 项目概述\n## 核心模块\n用户模块、订单模块、支付模块。",
            section_title="项目概述"
        ),
        create_mock_document_chunk(
            content="## 业务流程\n用户注册 → 登录 → 下单 → 支付。",
            section_title="业务流程"
        ),
        create_mock_document_chunk(
            content="## API 接口\n### 用户登录接口\nPOST /api/auth/login",
            section_title="API 接口"
        )
    ]
    
    service._files = mock_files
    service._chunks = mock_chunks
    
    # 计算解析成功率
    parse_rate = await service.calculate_parse_success_rate()
    assert parse_rate == 1.0, "解析成功率应该是 100%"
    
    # 计算文件覆盖度
    file_coverage, missing_materials = await service.calculate_file_coverage()
    
    assert file_coverage["readme"]["exists"] == True
    assert file_coverage["prd"]["exists"] == True
    assert file_coverage["api_doc"]["exists"] == True
    assert file_coverage["database_doc"]["exists"] == False
    assert file_coverage["code_file"]["exists"] == False
    
    # 计算文件覆盖度得分
    coverage_score = service.calculate_coverage_score(file_coverage)
    assert coverage_score == 0.6, f"文件覆盖度得分应该是 0.6（3/5），实际是 {coverage_score}"
    
    # 计算内容结构完整度
    content_structure = await service.calculate_content_structure()
    assert content_structure["has_title"] == True, "应该检测到标题"
    assert content_structure["has_module"] == True, "应该检测到模块说明"
    assert content_structure["has_flow"] == True, "应该检测到流程说明"
    
    content_structure_score = content_structure["score"]
    assert content_structure_score == 1.0, "内容结构得分应该是 1.0（3/3）"
    
    # 测试任务适配度
    supported_tasks, risky_tasks = service.analyze_task_suitability(file_coverage)
    
    # project_overview 需要 readme + prd ✓
    assert "project_overview" in supported_tasks, "project_overview 应该支持"
    
    # basic_module_summary 需要 readme + prd + api_doc ✓
    assert "basic_module_summary" in supported_tasks, "basic_module_summary 应该支持"
    
    # risk_handover_check 需要 readme + prd + api_doc + code_file ✗（缺少 code_file）
    assert "risk_handover_check" in risky_tasks, "risk_handover_check 应该是高风险"
    
    # call_chain_analysis 需要 code_file + api_doc ✗（缺少 code_file）
    assert "call_chain_analysis" in risky_tasks, "call_chain_analysis 应该是高风险"
    
    # 测试健康度评分
    # 解析成功率：1.0（100%）
    # 文件覆盖度：0.6（3/5）
    # 内容结构：1.0（3/3）
    health_score = service.calculate_health_score(
        parse_success_rate=1.0,
        coverage_score=0.6,
        content_structure_score=1.0
    )
    
    # 预期评分：(1.0×0.3 + 0.6×0.4 + 1.0×0.3) × 100
    # = (0.3 + 0.24 + 0.3) × 100 = 0.84 × 100 = 84 分
    # 属于"资料较完整"区间（80-100）
    assert health_score >= 60, f"健康度应该高于 60 分，实际是 {health_score}"
    
    print(f"\n=== 测试用例 2：README + PRD + 接口文档 ===")
    print(f"解析成功率: {parse_rate * 100:.0f}%")
    print(f"文件覆盖度得分: {coverage_score * 100:.0f}%")
    print(f"内容结构得分: {content_structure_score * 100:.0f}%")
    print(f"健康度评分: {health_score}")
    print(f"缺失资料: {missing_materials}")
    print(f"支持的任务: {supported_tasks}")
    print(f"高风险任务: {risky_tasks}")


# ========================================
# 测试用例 3：解析失败文件较多
# QA 文档测试项：
# 解析失败文件较多 → 解析成功率降低，健康度下降
# ========================================
@pytest.mark.asyncio
async def test_many_parse_failures():
    """
    测试场景：解析失败文件较多
    
    预期结果：
    - 解析成功率降低
    - 健康度下降
    """
    mock_db = MagicMock()
    service = HealthCheckService(mock_db, "test-project")
    
    # 模拟文件：5 个文件，3 个解析失败
    mock_files = [
        create_mock_file_asset("README.md", parse_status="parsed"),
        create_mock_file_asset("PRD.md", parse_status="failed"),
        create_mock_file_asset("API.md", parse_status="failed"),
        create_mock_file_asset("DB.md", parse_status="failed"),
        create_mock_file_asset("main.py", parse_status="parsed")
    ]
    
    service._files = mock_files
    service._chunks = []  # 没有切片
    
    # 计算解析成功率
    parse_rate = await service.calculate_parse_success_rate()
    # 5 个文件，2 个成功，成功率 40%
    assert parse_rate == 0.4, f"解析成功率应该是 40%，实际是 {parse_rate * 100:.0f}%"
    
    # 计算文件覆盖度（基于文件名，不管解析状态）
    file_coverage, missing_materials = await service.calculate_file_coverage()
    
    # README 和代码文件存在
    assert file_coverage["readme"]["exists"] == True
    assert file_coverage["code_file"]["exists"] == True
    
    # 计算文件覆盖度得分
    coverage_score = service.calculate_coverage_score(file_coverage)
    # 只有 readme 和 code_file，得分 2/5 = 0.4
    
    # 内容结构得分（没有切片）
    content_structure = await service.calculate_content_structure()
    content_structure_score = content_structure["score"]
    assert content_structure_score == 0.0, "没有切片时内容结构得分应该是 0"
    
    # 测试健康度评分
    # 解析成功率：0.4（40%）
    # 文件覆盖度：0.4（2/5）
    # 内容结构：0.0
    health_score = service.calculate_health_score(
        parse_success_rate=0.4,
        coverage_score=0.4,
        content_structure_score=0.0
    )
    
    # 预期评分：(0.4×0.3 + 0.4×0.4 + 0.0×0.3) × 100
    # = (0.12 + 0.16 + 0.0) × 100 = 0.28 × 100 = 28 分
    # 属于"资料严重不足"区间（0-39）
    assert health_score < 40, f"健康度应该低于 40 分，实际是 {health_score}"
    
    print(f"\n=== 测试用例 3：解析失败文件较多 ===")
    print(f"解析成功率: {parse_rate * 100:.0f}%")
    print(f"文件覆盖度得分: {coverage_score * 100:.0f}%")
    print(f"内容结构得分: {content_structure_score * 100:.0f}%")
    print(f"健康度评分: {health_score}")


# ========================================
# 测试用例 4：用户选择调用链分析但无代码
# QA 文档测试项：
# 用户选择调用链分析但无代码 → 提示不支持高可信调用链分析
# ========================================
@pytest.mark.asyncio
async def test_call_chain_without_code():
    """
    测试场景：用户选择调用链分析但无代码文件
    
    预期结果：
    - call_chain_analysis 应该在 risky_tasks 中
    - 提示缺少代码文件
    """
    mock_db = MagicMock()
    service = HealthCheckService(mock_db, "test-project")
    
    # 模拟文件：有接口文档，但没有代码文件
    mock_files = [
        create_mock_file_asset("README.md", parse_status="parsed"),
        create_mock_file_asset("PRD.md", parse_status="parsed"),
        create_mock_file_asset("API_接口文档.md", parse_status="parsed")
    ]
    
    service._files = mock_files
    service._chunks = []
    
    # 计算文件覆盖度
    file_coverage, missing_materials = await service.calculate_file_coverage()
    
    # 验证：没有代码文件
    assert file_coverage["code_file"]["exists"] == False, "代码文件应该不存在"
    assert "code_file" in missing_materials, "应该提示缺少代码文件"
    
    # 测试任务适配度
    supported_tasks, risky_tasks = service.analyze_task_suitability(file_coverage)
    
    # call_chain_analysis 需要 code_file + api_doc
    # 有 api_doc，但没有 code_file，所以是高风险
    assert "call_chain_analysis" in risky_tasks, "call_chain_analysis 应该是高风险"
    assert "call_chain_analysis" not in supported_tasks, "call_chain_analysis 不应该支持"
    
    print(f"\n=== 测试用例 4：调用链分析但无代码 ===")
    print(f"文件覆盖度: {file_coverage}")
    print(f"缺失资料: {missing_materials}")
    print(f"支持的任务: {supported_tasks}")
    print(f"高风险任务: {risky_tasks}")


# ========================================
# 测试用例 5：健康度低于 60
# QA 文档测试项：
# 健康度低于 60 → 生成前弹窗提示风险
# ========================================
@pytest.mark.asyncio
async def test_health_score_below_60():
    """
    测试场景：健康度评分低于 60
    
    预期结果：
    - 评分属于"资料不足"或"资料严重不足"区间
    - 建议中提示补充关键资料
    """
    mock_db = MagicMock()
    service = HealthCheckService(mock_db, "test-project")
    
    # 模拟：只有一个简单的文件，且解析失败
    mock_files = [
        create_mock_file_asset("notes.txt", parse_status="failed")
    ]
    
    service._files = mock_files
    service._chunks = []
    
    # 计算解析成功率
    parse_rate = await service.calculate_parse_success_rate()
    assert parse_rate == 0.0, "解析成功率应该是 0%"
    
    # 计算文件覆盖度
    file_coverage, missing_materials = await service.calculate_file_coverage()
    
    # notes.txt 不属于任何关键文件类型
    coverage_score = service.calculate_coverage_score(file_coverage)
    assert coverage_score == 0.0, "文件覆盖度得分应该是 0"
    
    # 内容结构得分
    content_structure = await service.calculate_content_structure()
    content_structure_score = content_structure["score"]
    
    # 测试健康度评分
    health_score = service.calculate_health_score(
        parse_success_rate=0.0,
        coverage_score=0.0,
        content_structure_score=content_structure_score
    )
    
    # 预期评分：0 分
    assert health_score < 60, f"健康度应该低于 60 分，实际是 {health_score}"
    
    # 测试生成建议
    recommendation = service.generate_recommendation(
        health_score=health_score,
        parse_success_rate=parse_rate,
        missing_materials=missing_materials,
        supported_tasks=[],
        risky_tasks=["project_overview", "basic_module_summary", "risk_handover_check", "call_chain_analysis"],
        content_structure=content_structure
    )
    
    # 验证建议中包含风险提示
    assert "资料严重不足" in recommendation or "资料不足" in recommendation, \
        f"建议应该提示资料不足，实际建议：{recommendation}"
    
    print(f"\n=== 测试用例 5：健康度低于 60 ===")
    print(f"解析成功率: {parse_rate * 100:.0f}%")
    print(f"文件覆盖度得分: {coverage_score * 100:.0f}%")
    print(f"健康度评分: {health_score}")
    print(f"评分等级: {get_score_level_text(health_score)}")
    print(f"建议: {recommendation}")


# ========================================
# 辅助函数：获取评分等级文本
# ========================================
def get_score_level_text(score: int) -> str:
    """
    根据评分获取等级文本
    """
    if score >= 80:
        return "资料较完整（80-100）"
    elif score >= 60:
        return "资料基本可用（60-79）"
    elif score >= 40:
        return "资料不足（40-59）"
    else:
        return "资料严重不足（0-39）"


# ========================================
# 测试用例 6：完整的健康度检查流程
# 测试 run_check 方法的完整流程
# ========================================
@pytest.mark.asyncio
async def test_full_health_check_flow():
    """
    测试场景：完整的健康度检查流程
    
    测试数据：
    - 文件：README.md, PRD.md, API.md, main.py, utils.py
    - 解析状态：全部成功
    - 切片内容：包含标题、模块、流程
    
    预期结果：
    - 文件覆盖度：4/5（缺少数据库说明）
    - 解析成功率：100%
    - 内容结构：完整
    - 健康度评分：较高
    """
    mock_db = MagicMock()
    service = HealthCheckService(mock_db, "test-project")
    
    # 模拟文件
    mock_files = [
        create_mock_file_asset("README.md", parse_status="parsed"),
        create_mock_file_asset("PRD_产品需求文档.md", parse_status="parsed"),
        create_mock_file_asset("API_接口说明.md", parse_status="parsed"),
        create_mock_file_asset("main.py", file_type="py", parse_status="parsed"),
        create_mock_file_asset("utils.py", file_type="py", parse_status="parsed")
    ]
    
    # 模拟切片
    mock_chunks = [
        create_mock_document_chunk(
            content="# 项目名称\n## 项目概述\n这是一个电商平台项目。",
            section_title="项目概述"
        ),
        create_mock_document_chunk(
            content="## 核心模块\n1. 用户模块\n2. 商品模块\n3. 订单模块\n4. 支付模块",
            section_title="核心模块"
        ),
        create_mock_document_chunk(
            content="## 业务流程\n用户浏览商品 → 加入购物车 → 提交订单 → 支付 → 发货",
            section_title="业务流程"
        ),
        create_mock_document_chunk(
            content="## API 接口\n### 创建订单\nPOST /api/orders",
            section_title="API 接口"
        )
    ]
    
    service._files = mock_files
    service._chunks = mock_chunks
    
    # 运行完整检查
    # 注意：这里我们不直接调用 run_check，因为它会创建数据库记录
    # 而是分别调用各个方法来验证
    
    # 1. 解析成功率
    parse_rate = await service.calculate_parse_success_rate()
    assert parse_rate == 1.0
    
    # 2. 文件覆盖度
    file_coverage, missing_materials = await service.calculate_file_coverage()
    
    # 验证文件覆盖
    assert file_coverage["readme"]["exists"] == True
    assert file_coverage["prd"]["exists"] == True
    assert file_coverage["api_doc"]["exists"] == True
    assert file_coverage["database_doc"]["exists"] == False  # 缺少数据库说明
    assert file_coverage["code_file"]["exists"] == True
    
    # 验证缺失资料
    assert "database_doc" in missing_materials, "应该提示缺少数据库说明"
    
    # 3. 文件覆盖度得分
    coverage_score = service.calculate_coverage_score(file_coverage)
    # 4/5 = 0.8
    assert coverage_score == 0.8, f"文件覆盖度得分应该是 0.8（4/5），实际是 {coverage_score}"
    
    # 4. 内容结构完整度
    content_structure = await service.calculate_content_structure()
    assert content_structure["has_title"] == True
    assert content_structure["has_module"] == True
    assert content_structure["has_flow"] == True
    
    content_structure_score = content_structure["score"]
    assert content_structure_score == 1.0
    
    # 5. 任务适配度
    supported_tasks, risky_tasks = service.analyze_task_suitability(file_coverage)
    
    # 分析各任务的支持情况：
    # - project_overview: readme + prd ✓ → 支持
    # - basic_module_summary: readme + prd + api_doc ✓ → 支持
    # - risk_handover_check: readme + prd + api_doc + code_file ✓ → 支持
    # - call_chain_analysis: code_file + api_doc ✓ → 支持
    
    assert "project_overview" in supported_tasks
    assert "basic_module_summary" in supported_tasks
    assert "risk_handover_check" in supported_tasks
    assert "call_chain_analysis" in supported_tasks
    assert len(risky_tasks) == 0, "所有任务都应该支持"
    
    # 6. 健康度评分
    health_score = service.calculate_health_score(
        parse_success_rate=1.0,
        coverage_score=0.8,
        content_structure_score=1.0
    )
    
    # 预期评分：(1.0×0.3 + 0.8×0.4 + 1.0×0.3) × 100
    # = (0.3 + 0.32 + 0.3) × 100 = 0.92 × 100 = 92 分
    # 属于"资料较完整"区间（80-100）
    assert health_score >= 80, f"健康度应该高于 80 分，实际是 {health_score}"
    
    print(f"\n=== 测试用例 6：完整健康度检查流程 ===")
    print(f"文件列表: {[f.file_name for f in mock_files]}")
    print(f"解析成功率: {parse_rate * 100:.0f}%")
    print(f"文件覆盖度得分: {coverage_score * 100:.0f}%")
    print(f"内容结构得分: {content_structure_score * 100:.0f}%")
    print(f"健康度评分: {health_score}")
    print(f"评分等级: {get_score_level_text(health_score)}")
    print(f"缺失资料: {missing_materials}")
    print(f"支持的任务: {supported_tasks}")
    print(f"高风险任务: {risky_tasks}")


# ========================================
# 运行所有测试
# ========================================
if __name__ == "__main__":
    print("=" * 60)
    print("Project Insight Copilot - 资料健康度评分测试")
    print("=" * 60)
    
    # 手动运行测试（不使用 pytest）
    import asyncio
    
    async def run_all_tests():
        await test_single_readme_file()
        await test_readme_prd_api_docs()
        await test_many_parse_failures()
        await test_call_chain_without_code()
        await test_health_score_below_60()
        await test_full_health_check_flow()
        
        print("\n" + "=" * 60)
        print("所有测试完成！")
        print("=" * 60)
    
    asyncio.run(run_all_tests())
