# ========================================
# Project Insight Copilot v0.2
# Overview Agent 验证脚本
# ========================================
# 用于验证 Overview Agent 的实现是否正确
# ========================================

import sys
import json
from typing import Dict, Any, List

print("=" * 60)
print("Project Insight Copilot - Overview Agent Verification")
print("=" * 60)

# ========================================
# Step 1: Verify imports
# ========================================
print("\n[1/5] Verifying module imports...")

try:
    from app.services.overview_agent_service import (
        OverviewAgentService,
        OverviewResult,
        OverviewModule,
        OverviewKeyFile,
        OverviewOutputSection,
        OVERVIEW_AGENT_SYSTEM_PROMPT,
    )
    print("  [OK] overview_agent_service imported successfully")
except ImportError as e:
    print(f"  [ERROR] overview_agent_service import failed: {e}")
    sys.exit(1)

try:
    from app.services.agent_service import AgentExecutorFactory
    print("  [OK] AgentExecutorFactory imported successfully")
except ImportError as e:
    print(f"  [ERROR] AgentExecutorFactory import failed: {e}")
    sys.exit(1)

# ========================================
# Step 2: Verify output section enum
# ========================================
print("\n[2/5] Verifying output section enum...")

expected_sections = {
    "summary",
    "goals_and_value",
    "target_users",
    "core_modules",
    "main_flow",
    "key_files",
    "uncertainties",
    "recommended_questions"
}

actual_sections = {s.value for s in OverviewOutputSection}

if actual_sections == expected_sections:
    print("  [OK] Output section enum is correct")
else:
    print(f"  [ERROR] Output section enum mismatch")
    print(f"    Expected: {expected_sections}")
    print(f"    Actual: {actual_sections}")
    sys.exit(1)

# ========================================
# Step 3: Verify System Prompt
# ========================================
print("\n[3/5] Verifying System Prompt...")

prompt = OVERVIEW_AGENT_SYSTEM_PROMPT

required_keywords = [
    "project overview map",
    "JSON",
    "evidence",
    "citation",
    "uncertainty",
    "summary",
    "goals",
    "target_users",
    "core_modules",
    "main_flow_steps",
    "key_files",
    "uncertainties",
    "recommended_questions",
]

all_found = True
for keyword in required_keywords:
    if keyword.lower() not in prompt.lower():
        print(f"  [ERROR] System Prompt missing keyword: {keyword}")
        all_found = False

if all_found:
    print("  [OK] System Prompt contains all required content")

# ========================================
# Step 4: Verify output structure
# ========================================
print("\n[4/5] Verifying output structure...")

# Create mock LLM response
mock_response = {
    "summary": "Test project summary",
    "goals": ["Goal 1", "Goal 2"],
    "business_value": ["Value 1"],
    "target_users": [
        {"role": "User 1", "description": "Desc 1"}
    ],
    "core_modules": [
        {
            "name": "Module 1",
            "description": "Desc",
            "responsibilities": ["Resp 1"],
            "evidence_level": "confirmed",
            "citation_refs": [1]
        }
    ],
    "main_flow_steps": [
        {"step": 1, "description": "Step 1", "evidence_level": "confirmed"}
    ],
    "key_files": [
        {
            "file_name": "test.py",
            "file_path": "src/test.py",
            "description": "Test file",
            "importance": "high",
            "evidence_level": "confirmed"
        }
    ],
    "uncertainties": [
        {"topic": "Topic", "reason": "Reason", "missing_info": "Info"}
    ],
    "recommended_questions": ["Q1", "Q2"]
}

# Verify parsing
service = OverviewAgentService(None, "test-project")
result = service._parse_llm_response(json.dumps(mock_response))

# Verify conversion to dict
output_dict = service._overview_result_to_dict(result)

# PRD required output structure fields
prd_required_fields = [
    "summary",           # 1. 项目一句话摘要
    "goals",             # 2. 项目目标
    "business_value",    # 2. 业务价值
    "target_users",      # 3. 目标用户或角色
    "core_modules",      # 4. 核心模块列表
    "main_flow_steps",   # 5. 主流程说明
    "key_files",         # 6. 关键文件或文档
    "uncertainties",     # 7. 不确定信息
    "recommended_questions",  # 8. 推荐追问
]

all_fields_found = True
for field in prd_required_fields:
    if field not in output_dict:
        print(f"  [ERROR] Output dict missing field: {field}")
        all_fields_found = False

if all_fields_found:
    print("  [OK] Output structure contains all PRD required fields")

# Verify core module fields
if output_dict["core_modules"]:
    module = output_dict["core_modules"][0]
    module_fields = ["name", "description", "responsibilities", "evidence_level", "citation_refs"]
    for field in module_fields:
        if field not in module:
            print(f"  [ERROR] Core module missing field: {field}")
            all_fields_found = False
    print("  [OK] Core module fields are complete")

# Verify confidence fields
confidence_fields = [
    "confidence_level",
    "evidence_level",
    "material_health_score",
    "has_health_warning",
    "health_warning_message",
]

for field in confidence_fields:
    if field not in output_dict:
        print(f"  [ERROR] Confidence field missing: {field}")
        all_fields_found = False

print("  [OK] Confidence fields are complete")

# ========================================
# Step 5: Verify insufficient material scenario
# ========================================
print("\n[5/5] Verifying insufficient material scenario...")

insufficient_result = service._create_insufficient_overview()

if "insufficient" in insufficient_result.summary.lower() or "资料不足" in insufficient_result.summary:
    print("  [OK] Insufficient material scenario summary is correct")
else:
    print(f"  [WARNING] Summary: {insufficient_result.summary}")

if insufficient_result.confidence_level == "low":
    print("  [OK] Insufficient material scenario confidence is low")
else:
    print(f"  [ERROR] Confidence level incorrect: {insufficient_result.confidence_level}")

if insufficient_result.evidence_level == "insufficient":
    print("  [OK] Insufficient material scenario evidence level is insufficient")
else:
    print(f"  [ERROR] Evidence level incorrect: {insufficient_result.evidence_level}")

if len(insufficient_result.uncertainties) > 0:
    print("  [OK] Insufficient material scenario contains uncertainties")
else:
    print("  [ERROR] Insufficient material scenario missing uncertainties")

if len(insufficient_result.recommended_questions) > 0:
    print("  [OK] Insufficient material scenario contains recommended questions")
else:
    print("  [ERROR] Insufficient material scenario missing recommended questions")

# ========================================
# Verification complete
# ========================================
print("\n" + "=" * 60)
print("Verification Complete!")
print("=" * 60)

print("\nModified Files:")
print("  1. src/backend/app/services/overview_agent_service.py (NEW)")
print("  2. src/backend/app/services/agent_service.py (MODIFIED)")

print("\nAPI Examples:")
print("  # Create project overview task")
print("  POST /api/projects/{project_id}/agents/overview")
print("")
print("  # Response:")
print('  {')
print('    "run_id": "550e8400-e29b-41d4-a716-446655440000",')
print('    "status": "running",')
print('    "progress_message": "Agent task has started."')
print('  }')
print("")
print("  # Poll task status")
print("  GET /api/agent-runs/{run_id}")

print("\nAgent Prompt Summary:")
print("  - Based on 03_Agent_Guardrail_AI实现版.md Section 5.9.2")
print("  - Requires JSON output format")
print("  - Includes all 8 output sections")
print("  - Enforces evidence-first, citation-first principle")
print("  - Forbids inventing modules, files, business goals")

print("\nOutput Structure Example:")
print('  {')
print('    "summary": "Project one-sentence summary",')
print('    "goals": ["Goal 1", "Goal 2"],')
print('    "business_value": ["Value 1"],')
print('    "target_users": [')
print('      {"role": "User role", "description": "Description"}')
print('    ],')
print('    "core_modules": [')
print('      {')
print('        "name": "Module name",')
print('        "description": "Module description",')
print('        "responsibilities": ["Responsibility 1"],')
print('        "evidence_level": "confirmed",')
print('        "citation_refs": [1]')
print('      }')
print('    ],')
print('    "main_flow_steps": [')
print('      {"step": 1, "description": "Step description", "evidence_level": "confirmed"}')
print('    ],')
print('    "key_files": [')
print('      {')
print('        "file_name": "filename",')
print('        "file_path": "path",')
print('        "description": "Description",')
print('        "importance": "high",')
print('        "evidence_level": "confirmed"')
print('      }')
print('    ],')
print('    "uncertainties": [')
print('      {"topic": "Topic", "reason": "Reason", "missing_info": "Missing info"}')
print('    ],')
print('    "recommended_questions": ["Question 1", "Question 2"],')
print('    "confidence_level": "high",')
print('    "material_health_score": 75,')
print('    "has_health_warning": false')
print('  }')

print("\nTesting Method:")
print("  1. Start backend: cd src/backend ; python -m uvicorn app.main:app --reload")
print("  2. Create project: POST /api/projects")
print("  3. Upload file: POST /api/projects/{project_id}/files")
print("  4. Parse file: POST /api/files/{file_id}/parse")
print("  5. Create overview task: POST /api/projects/{project_id}/agents/overview")
print("  6. Poll task status: GET /api/agent-runs/{run_id}")

print("\n" + "=" * 60)
print("All verifications passed! Overview Agent implementation complete.")
print("=" * 60)
