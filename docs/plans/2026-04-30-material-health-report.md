# MaterialHealthReport 实现计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 实现资料健康度报告模型与基础 API，包括 MaterialHealthReport 数据模型、POST /api/projects/{project_id}/health-check 和 GET /api/projects/{project_id}/health-report/latest 接口。

**Architecture:** 采用轻量同步模式，基于数据库统计计算健康度评分，不依赖大模型调用。评分基于客观指标：解析成功率和文件覆盖度各占 50% 权重。

**Tech Stack:** Python 3.11+, FastAPI, SQLAlchemy 2.0 (async), Pydantic v2, SQLite (aiosqlite)

---

## 任务 1: 创建 MaterialHealthReport 数据模型

**Files:**
- Create: `src/backend/app/models/material_health_report.py`
- Modify: `src/backend/app/models/__init__.py`

**Step 1: 创建数据模型文件**

创建 `src/backend/app/models/material_health_report.py`，内容如下：

```python
# ========================================
# Project Insight Copilot v0.2
# MaterialHealthReport 数据模型
# ========================================
# 存储资料健康度检查报告
# ========================================

import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List

from sqlalchemy import String, Text, DateTime, Integer, Float, func, ForeignKey
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class MaterialHealthReport(Base):
    """
    资料健康度报告数据模型
    
    用于存储每次健康度检查的结果，包含：
    - 健康度评分（0-100）
    - 解析成功率
    - 文件覆盖度
    - 缺失资料提示
    - 任务适配度判断
    - 系统建议
    
    字段说明：
    - id: 报告唯一标识符（UUID）
    - project_id: 所属项目 ID（外键）
    - health_score: 0-100 健康度评分
    - parse_success_rate: 解析成功率（0.0-1.0）
    - file_coverage: 文件类型覆盖情况（JSON）
    - missing_materials: 缺失的关键文件类型列表（JSON）
    - supported_tasks: 当前资料支持的分析任务列表（JSON）
    - risky_tasks: 当前资料不适合的分析任务列表（JSON）
    - recommendation: 系统建议文本
    - created_at: 创建时间
    """
    
    __tablename__ = "material_health_reports"
    
    # 主键：使用 UUID 作为报告标识符
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        comment="报告唯一标识符"
    )
    
    # 所属项目 ID
    project_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属项目 ID"
    )
    
    # 健康度评分（0-100）
    # 计算方式：(解析成功率 × 50% + 文件覆盖度 × 50%) × 100
    health_score: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="健康度评分（0-100）"
    )
    
    # 解析成功率（0.0-1.0）
    # 计算方式：已解析成功的文件数 / 总文件数
    parse_success_rate: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
        comment="解析成功率（0.0-1.0）"
    )
    
    # 文件类型覆盖情况（JSON）
    # 结构示例：
    # {
    #   "readme": {"exists": true, "count": 1},
    #   "prd": {"exists": true, "count": 2},
    #   "api_doc": {"exists": false, "count": 0},
    #   "database_doc": {"exists": false, "count": 0},
    #   "code_file": {"exists": true, "count": 5}
    # }
    file_coverage: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        comment="文件类型覆盖情况"
    )
    
    # 缺失的关键文件类型列表（JSON）
    # 示例：["api_doc", "database_doc"]
    missing_materials: Mapped[Optional[List[str]]] = mapped_column(
        JSON,
        nullable=True,
        comment="缺失的关键文件类型列表"
    )
    
    # 当前资料支持的分析任务列表（JSON）
    # 示例：["project_overview", "basic_module_summary"]
    supported_tasks: Mapped[Optional[List[str]]] = mapped_column(
        JSON,
        nullable=True,
        comment="当前资料支持的分析任务列表"
    )
    
    # 当前资料不适合的分析任务列表（JSON）
    # 示例：["call_chain_analysis", "database_analysis"]
    risky_tasks: Mapped[Optional[List[str]]] = mapped_column(
        JSON,
        nullable=True,
        comment="当前资料不适合的分析任务列表"
    )
    
    # 系统建议文本
    recommendation: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="系统建议文本"
    )
    
    # 创建时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        comment="创建时间"
    )
    
    # 关系：关联到 Project 模型
    # 用于通过报告查询所属项目
    project: Mapped["Project"] = relationship(  # noqa: F821
        "Project",
        lazy="select"
    )
    
    def __repr__(self) -> str:
        return f"<MaterialHealthReport(id={self.id}, project_id={self.project_id}, score={self.health_score})>"
    
    def to_dict(self) -> Dict[str, Any]:
        """
        将模型转换为字典格式
        用于 API 响应
        """
        return {
            "report_id": self.id,
            "project_id": self.project_id,
            "health_score": self.health_score,
            "parse_success_rate": self.parse_success_rate,
            "file_coverage": self.file_coverage,
            "missing_materials": self.missing_materials,
            "supported_tasks": self.supported_tasks,
            "risky_tasks": self.risky_tasks,
            "recommendation": self.recommendation,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
    
    def get_score_level(self) -> str:
        """
        获取评分等级
        根据 PRD 中的评分建议：
        - 80-100: 资料较完整
        - 60-79: 资料基本可用
        - 40-59: 资料不足
        - 0-39: 资料严重不足
        """
        if self.health_score >= 80:
            return "excellent"
        elif self.health_score >= 60:
            return "good"
        elif self.health_score >= 40:
            return "poor"
        else:
            return "critical"
    
    def get_score_level_display(self) -> str:
        """
        获取评分等级的显示文本
        """
        level_map = {
            "excellent": "资料较完整",
            "good": "资料基本可用",
            "poor": "资料不足",
            "critical": "资料严重不足"
        }
        return level_map.get(self.get_score_level(), "未知")
```

**Step 2: 更新模型导出文件**

修改 `src/backend/app/models/__init__.py`，添加新模型的导入。

读取现有内容后，添加以下导入：

```python
from app.models.material_health_report import MaterialHealthReport
```

并确保 `MaterialHealthReport` 被导出（添加到 `__all__` 列表或直接导入）。

**Step 3: 验证模型语法**

在后端目录运行 Python 语法检查：

```bash
cd e:\jianzhi\InsightCopilot\src\backend
python -m py_compile app/models/material_health_report.py
```

预期：无错误输出

---

## 任务 2: 创建 Pydantic Schemas

**Files:**
- Create: `src/backend/app/schemas/material_health_report.py`

**Step 1: 创建 Pydantic 模型文件**

创建 `src/backend/app/schemas/material_health_report.py`，内容如下：

```python
# ========================================
# Project Insight Copilot v0.2
# MaterialHealthReport Pydantic 模型
# ========================================
# 定义健康度报告的 API 请求/响应数据模型
# ========================================

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# ========================================
# 嵌套模型
# ========================================

class FileCoverageItem(BaseModel):
    """
    单个文件类型的覆盖情况
    """
    
    exists: bool = Field(description="该类型文件是否存在")
    count: int = Field(description="该类型文件的数量")
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {"exists": True, "count": 2}
            ]
        }
    }


class FileCoverage(BaseModel):
    """
    文件类型覆盖情况
    """
    
    readme: FileCoverageItem = Field(description="README 文件覆盖情况")
    prd: FileCoverageItem = Field(description="PRD/需求文档覆盖情况")
    api_doc: FileCoverageItem = Field(description="接口文档覆盖情况")
    database_doc: FileCoverageItem = Field(description="数据库说明覆盖情况")
    code_file: FileCoverageItem = Field(description="代码文件覆盖情况")
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "readme": {"exists": True, "count": 1},
                    "prd": {"exists": True, "count": 2},
                    "api_doc": {"exists": False, "count": 0},
                    "database_doc": {"exists": False, "count": 0},
                    "code_file": {"exists": True, "count": 5}
                }
            ]
        }
    }


# ========================================
# 响应模型
# ========================================

class HealthReportResponse(BaseModel):
    """
    健康度报告的响应模型
    用于 POST /api/projects/{project_id}/health-check 
    和 GET /api/projects/{project_id}/health-report/latest 的响应
    """
    
    report_id: str = Field(description="报告唯一标识符")
    project_id: str = Field(description="所属项目 ID")
    health_score: int = Field(ge=0, le=100, description="健康度评分（0-100）")
    parse_success_rate: float = Field(ge=0.0, le=1.0, description="解析成功率（0.0-1.0）")
    file_coverage: Dict[str, Any] = Field(description="文件类型覆盖情况")
    missing_materials: List[str] = Field(default_factory=list, description="缺失的关键文件类型列表")
    supported_tasks: List[str] = Field(default_factory=list, description="当前资料支持的分析任务列表")
    risky_tasks: List[str] = Field(default_factory=list, description="当前资料不适合的分析任务列表")
    recommendation: Optional[str] = Field(default=None, description="系统建议文本")
    created_at: datetime = Field(description="创建时间")
    
    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "examples": [
                {
                    "report_id": "550e8400-e29b-41d4-a716-446655440000",
                    "project_id": "550e8400-e29b-41d4-a716-446655440001",
                    "health_score": 62,
                    "parse_success_rate": 0.86,
                    "file_coverage": {
                        "readme": {"exists": True, "count": 1},
                        "prd": {"exists": True, "count": 2},
                        "api_doc": {"exists": False, "count": 0},
                        "database_doc": {"exists": False, "count": 0},
                        "code_file": {"exists": True, "count": 5}
                    },
                    "missing_materials": ["api_doc", "database_doc"],
                    "supported_tasks": ["project_overview", "basic_module_summary"],
                    "risky_tasks": ["call_chain_analysis", "database_analysis", "risk_analysis"],
                    "recommendation": "当前资料支持项目背景理解和基础模块梳理，但缺少接口文档和数据库说明，不建议进行调用链分析和数据库结构分析。建议补充：数据库字典、核心接口文档。",
                    "created_at": "2026-04-30T12:00:00Z"
                }
            ]
        }
    }
    
    def get_score_level(self) -> str:
        """
        获取评分等级
        """
        if self.health_score >= 80:
            return "excellent"
        elif self.health_score >= 60:
            return "good"
        elif self.health_score >= 40:
            return "poor"
        else:
            return "critical"


class HealthCheckRequest(BaseModel):
    """
    健康度检查请求模型
    目前为空，预留未来扩展字段
    """
    
    model_config = {
        "json_schema_extra": {
            "examples": [{}]
        }
    }
```

**Step 2: 验证模型语法**

```bash
cd e:\jianzhi\InsightCopilot\src\backend
python -m py_compile app/schemas/material_health_report.py
```

预期：无错误输出

---

## 任务 3: 创建健康度计算服务

**Files:**
- Create: `src/backend/app/services/health_check_service.py`

**Step 1: 创建健康度计算服务**

创建 `src/backend/app/services/health_check_service.py`，内容如下：

```python
# ========================================
# Project Insight Copilot v0.2
# Health Check Service
# ========================================
# 资料健康度检查计算服务
# 基于客观统计计算健康度评分，不依赖大模型
# ========================================

from typing import Dict, Any, List, Tuple, Optional
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.models.file_asset import FileAsset
from app.models.material_health_report import MaterialHealthReport


# ========================================
# 常量定义
# ========================================

# 关键文件类型定义
# 每个类型包含：类型标识、显示名称、文件名匹配规则
KEY_FILE_TYPES = [
    {
        "key": "readme",
        "display_name": "README 文件",
        "patterns": ["readme", "readme.md", "readme.txt"]
    },
    {
        "key": "prd",
        "display_name": "PRD/需求文档",
        "patterns": ["prd", "需求", "product", "requirement", "spec"]
    },
    {
        "key": "api_doc",
        "display_name": "接口文档",
        "patterns": ["api", "接口", "openapi", "swagger", "postman"]
    },
    {
        "key": "database_doc",
        "display_name": "数据库说明",
        "patterns": ["database", "db", "数据库", "schema", "字典"]
    },
    {
        "key": "code_file",
        "display_name": "代码文件",
        "patterns": [".py", ".js", ".ts", ".java", ".go", ".rs", ".cpp", ".c", ".h", ".cs", ".php", ".rb"]
    }
]

# 分析任务定义
# 每个任务包含：任务标识、显示名称、所需的关键文件类型
ANALYSIS_TASKS = [
    {
        "key": "project_overview",
        "display_name": "项目全景地图",
        "required_files": ["readme", "prd"]
    },
    {
        "key": "basic_module_summary",
        "display_name": "基础模块梳理",
        "required_files": ["readme", "prd", "api_doc"]
    },
    {
        "key": "risk_analysis",
        "display_name": "风险分析",
        "required_files": ["readme", "prd", "api_doc", "code_file"]
    },
    {
        "key": "call_chain_analysis",
        "display_name": "调用链分析",
        "required_files": ["code_file", "api_doc"]
    },
    {
        "key": "database_analysis",
        "display_name": "数据库分析",
        "required_files": ["database_doc", "code_file"]
    }
]

# 评分权重
PARSE_SUCCESS_WEIGHT = 0.5  # 解析成功率权重
FILE_COVERAGE_WEIGHT = 0.5  # 文件覆盖度权重


@dataclass
class HealthCheckResult:
    """
    健康度检查结果
    """
    health_score: int
    parse_success_rate: float
    file_coverage: Dict[str, Any]
    missing_materials: List[str]
    supported_tasks: List[str]
    risky_tasks: List[str]
    recommendation: str


class HealthCheckService:
    """
    资料健康度检查服务
    
    核心功能：
    1. 统计解析成功率
    2. 统计文件覆盖度
    3. 计算健康度评分
    4. 判断任务适配度
    5. 生成系统建议
    """
    
    def __init__(self, db: AsyncSession, project_id: str):
        """
        初始化健康度检查服务
        
        参数：
        - db: 数据库会话
        - project_id: 项目 ID
        """
        self.db = db
        self.project_id = project_id
        self._files: Optional[List[FileAsset]] = None
    
    async def _get_project_files(self) -> List[FileAsset]:
        """
        获取项目的所有文件（缓存）
        """
        if self._files is None:
            query = select(FileAsset).where(FileAsset.project_id == self.project_id)
            result = await self.db.execute(query)
            self._files = result.scalars().all()
        return self._files
    
    async def calculate_parse_success_rate(self) -> float:
        """
        计算解析成功率
        
        解析成功率 = 已解析成功的文件数 / 总文件数
        
        已解析成功的定义：parse_status 为 "parsed" 或 "indexed"
        
        返回：
        - 0.0-1.0 的浮点数，如果没有文件则返回 0.0
        """
        files = await self._get_project_files()
        
        if not files:
            return 0.0
        
        # 统计已解析成功的文件数
        success_count = 0
        for file in files:
            if file.parse_status in ["parsed", "indexed"]:
                success_count += 1
        
        return success_count / len(files)
    
    async def calculate_file_coverage(self) -> Tuple[Dict[str, Any], List[str]]:
        """
        计算文件覆盖度
        
        返回：
        - file_coverage: 各类型文件的覆盖情况
        - missing_materials: 缺失的文件类型列表
        """
        files = await self._get_project_files()
        file_names = [f.file_name.lower() for f in files]
        file_types = [f.file_type or "" for f in files]
        
        file_coverage = {}
        missing_materials = []
        
        for file_type_info in KEY_FILE_TYPES:
            key = file_type_info["key"]
            patterns = file_type_info["patterns"]
            
            # 统计该类型的文件数量
            count = 0
            for i, file_name in enumerate(file_names):
                # 检查文件名是否匹配任何模式
                for pattern in patterns:
                    if pattern in file_name:
                        count += 1
                        break
                
                # 对于代码文件，额外检查文件扩展名
                if key == "code_file":
                    ext = file_types[i]
                    if ext in ["py", "js", "ts", "java", "go", "rs", "cpp", "c", "cs", "php", "rb"]:
                        count += 1
            
            exists = count > 0
            file_coverage[key] = {"exists": exists, "count": count}
            
            if not exists:
                missing_materials.append(key)
        
        return file_coverage, missing_materials
    
    def calculate_coverage_score(self, file_coverage: Dict[str, Any]) -> float:
        """
        计算文件覆盖度得分
        
        文件覆盖度得分 = 已覆盖的关键文件类型数 / 总关键文件类型数
        
        返回：
        - 0.0-1.0 的浮点数
        """
        total_types = len(KEY_FILE_TYPES)
        if total_types == 0:
            return 0.0
        
        covered_count = 0
        for key in file_coverage:
            if file_coverage[key]["exists"]:
                covered_count += 1
        
        return covered_count / total_types
    
    def calculate_health_score(
        self,
        parse_success_rate: float,
        coverage_score: float
    ) -> int:
        """
        计算健康度评分
        
        健康度评分 = (解析成功率 × 50% + 文件覆盖度 × 50%) × 100
        
        参数：
        - parse_success_rate: 解析成功率（0.0-1.0）
        - coverage_score: 文件覆盖度得分（0.0-1.0）
        
        返回：
        - 0-100 的整数评分
        """
        score = (
            parse_success_rate * PARSE_SUCCESS_WEIGHT +
            coverage_score * FILE_COVERAGE_WEIGHT
        ) * 100
        
        # 取整并确保在 0-100 范围内
        return max(0, min(100, int(round(score))))
    
    def analyze_task_suitability(
        self,
        file_coverage: Dict[str, Any]
    ) -> Tuple[List[str], List[str]]:
        """
        分析任务适配度
        
        判断规则：
        - 如果任务需要的所有关键文件类型都存在 → 支持
        - 如果任务需要的关键文件类型缺少任何一个 → 高风险
        
        参数：
        - file_coverage: 文件覆盖情况
        
        返回：
        - supported_tasks: 支持的任务列表
        - risky_tasks: 高风险的任务列表
        """
        supported_tasks = []
        risky_tasks = []
        
        for task in ANALYSIS_TASKS:
            task_key = task["key"]
            required_files = task["required_files"]
            
            # 检查是否所有需要的文件类型都存在
            all_exist = True
            for req_file in required_files:
                if req_file not in file_coverage or not file_coverage[req_file]["exists"]:
                    all_exist = False
                    break
            
            if all_exist:
                supported_tasks.append(task_key)
            else:
                risky_tasks.append(task_key)
        
        return supported_tasks, risky_tasks
    
    def generate_recommendation(
        self,
        health_score: int,
        parse_success_rate: float,
        missing_materials: List[str],
        supported_tasks: List[str],
        risky_tasks: List[str]
    ) -> str:
        """
        生成系统建议文本
        
        根据健康度评分、缺失资料、任务适配度生成建议
        """
        parts = []
        
        # 评分等级说明
        if health_score >= 80:
            parts.append("当前资料较完整，可以进行高可信分析。")
        elif health_score >= 60:
            parts.append("当前资料基本可用，可以继续进行分析，但部分结论可能需要验证。")
        elif health_score >= 40:
            parts.append("当前资料不足，建议补充关键资料后再进行结构化分析。")
        else:
            parts.append("当前资料严重不足，不建议生成结构化分析。")
        
        # 解析成功率说明
        if parse_success_rate < 1.0:
            failed_count = int((1 - parse_success_rate) * 10)
            parts.append(f"部分文件解析失败（成功率 {parse_success_rate*100:.0f}%），可能影响分析结果的完整性。")
        
        # 支持的任务
        if supported_tasks:
            task_names = []
            for task in ANALYSIS_TASKS:
                if task["key"] in supported_tasks:
                    task_names.append(task["display_name"])
            parts.append(f"当前资料可以支持：{'、'.join(task_names)}。")
        
        # 风险任务
        if risky_tasks:
            task_names = []
            for task in ANALYSIS_TASKS:
                if task["key"] in risky_tasks:
                    task_names.append(task["display_name"])
            parts.append(f"当前资料不足以可靠支持：{'、'.join(task_names)}。")
        
        # 缺失资料建议
        if missing_materials:
            material_names = []
            for file_type in KEY_FILE_TYPES:
                if file_type["key"] in missing_materials:
                    material_names.append(file_type["display_name"])
            parts.append(f"建议补充：{'、'.join(material_names)}。")
        
        return " ".join(parts)
    
    async def run_check(self) -> HealthCheckResult:
        """
        执行完整的健康度检查
        
        返回：
        - HealthCheckResult: 检查结果
        """
        # 1. 计算解析成功率
        parse_success_rate = await self.calculate_parse_success_rate()
        
        # 2. 计算文件覆盖度
        file_coverage, missing_materials = await self.calculate_file_coverage()
        
        # 3. 计算文件覆盖度得分
        coverage_score = self.calculate_coverage_score(file_coverage)
        
        # 4. 计算健康度评分
        health_score = self.calculate_health_score(parse_success_rate, coverage_score)
        
        # 5. 分析任务适配度
        supported_tasks, risky_tasks = self.analyze_task_suitability(file_coverage)
        
        # 6. 生成建议
        recommendation = self.generate_recommendation(
            health_score=health_score,
            parse_success_rate=parse_success_rate,
            missing_materials=missing_materials,
            supported_tasks=supported_tasks,
            risky_tasks=risky_tasks
        )
        
        return HealthCheckResult(
            health_score=health_score,
            parse_success_rate=parse_success_rate,
            file_coverage=file_coverage,
            missing_materials=missing_materials,
            supported_tasks=supported_tasks,
            risky_tasks=risky_tasks,
            recommendation=recommendation
        )
    
    async def create_report(self, result: HealthCheckResult) -> MaterialHealthReport:
        """
        根据检查结果创建 MaterialHealthReport 记录
        
        参数：
        - result: 健康度检查结果
        
        返回：
        - MaterialHealthReport: 报告记录
        """
        report = MaterialHealthReport(
            project_id=self.project_id,
            health_score=result.health_score,
            parse_success_rate=result.parse_success_rate,
            file_coverage=result.file_coverage,
            missing_materials=result.missing_materials,
            supported_tasks=result.supported_tasks,
            risky_tasks=result.risky_tasks,
            recommendation=result.recommendation
        )
        
        self.db.add(report)
        await self.db.commit()
        await self.db.refresh(report)
        
        return report


async def run_health_check(
    db: AsyncSession,
    project_id: str
) -> MaterialHealthReport:
    """
    执行健康度检查并创建报告的便捷函数
    
    参数：
    - db: 数据库会话
    - project_id: 项目 ID
    
    返回：
    - MaterialHealthReport: 报告记录
    """
    service = HealthCheckService(db, project_id)
    result = await service.run_check()
    report = await service.create_report(result)
    return report


async def get_latest_report(
    db: AsyncSession,
    project_id: str
) -> Optional[MaterialHealthReport]:
    """
    获取项目的最新健康度报告
    
    参数：
    - db: 数据库会话
    - project_id: 项目 ID
    
    返回：
    - MaterialHealthReport: 最新报告，如果没有则返回 None
    """
    query = (
        select(MaterialHealthReport)
        .where(MaterialHealthReport.project_id == project_id)
        .order_by(MaterialHealthReport.created_at.desc())
        .limit(1)
    )
    
    result = await db.execute(query)
    return result.scalar_one_or_none()
```

**Step 2: 验证服务语法**

```bash
cd e:\jianzhi\InsightCopilot\src\backend
python -m py_compile app/services/health_check_service.py
```

预期：无错误输出

---

## 任务 4: 创建 API 路由

**Files:**
- Create: `src/backend/app/api/health_check.py`

**Step 1: 创建 API 路由文件**

创建 `src/backend/app/api/health_check.py`，内容如下：

```python
# ========================================
# Project Insight Copilot v0.2
# 健康度检查 API 路由
# ========================================
# 实现资料健康度检查的 API 端点
# ========================================

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.project import Project
from app.models.material_health_report import MaterialHealthReport
from app.schemas.material_health_report import (
    HealthReportResponse,
    HealthCheckRequest,
)
from app.services.health_check_service import (
    run_health_check,
    get_latest_report,
)

# 创建路由
router = APIRouter()


# ========================================
# 辅助函数
# ========================================

async def _get_project_or_404(
    project_id: str,
    db: AsyncSession
) -> Project:
    """
    获取项目，如果不存在则返回 404
    
    参数：
    - project_id: 项目 ID
    - db: 数据库会话
    
    返回：
    - Project 实例
    
    异常：
    - HTTPException: 404 如果项目不存在或已删除
    """
    query = select(Project).where(Project.id == project_id, Project.status != "deleted")
    result = await db.execute(query)
    project = result.scalar_one_or_none()
    
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"项目不存在或已删除: {project_id}"
        )
    
    return project


# ========================================
# POST /api/projects/{project_id}/health-check
# ========================================

@router.post(
    "/projects/{project_id}/health-check",
    response_model=HealthReportResponse,
    status_code=status.HTTP_201_CREATED,
    summary="执行资料健康度检查",
    description="执行资料健康度检查并生成报告，基于文件解析状态和文件类型覆盖度计算评分"
)
async def perform_health_check(
    project_id: str,
    request: Optional[HealthCheckRequest] = None,
    db: AsyncSession = Depends(get_db)
) -> MaterialHealthReport:
    """
    执行资料健康度检查
    
    流程：
    1. 验证项目是否存在
    2. 检查项目是否有上传文件
    3. 计算解析成功率
    4. 计算文件覆盖度
    5. 计算健康度评分
    6. 分析任务适配度
    7. 生成系统建议
    8. 保存报告并返回
    
    参数：
    - project_id: 项目唯一标识符
    - request: 请求体（预留扩展，目前为空）
    
    返回：
    - HealthReportResponse: 健康度报告
    
    错误：
    - 404: 项目不存在
    - 400: 项目没有上传任何文件
    - 500: 检查过程中出现错误
    """
    # 1. 验证项目是否存在
    await _get_project_or_404(project_id, db)
    
    # 2. 导入 FileAsset（延迟导入避免循环依赖）
    from app.models.file_asset import FileAsset
    
    # 3. 检查项目是否有文件
    count_query = select(func.count()).where(FileAsset.project_id == project_id)
    from sqlalchemy import func
    count_result = await db.execute(count_query)
    file_count = count_result.scalar() or 0
    
    if file_count == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="项目没有上传任何文件，无法进行健康度检查"
        )
    
    try:
        # 4. 执行健康度检查
        report = await run_health_check(db, project_id)
        return report
        
    except HTTPException:
        # 已经处理过的异常，直接抛出
        raise
    except Exception as e:
        # 其他异常
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"健康度检查失败: {str(e)}"
        )


# ========================================
# GET /api/projects/{project_id}/health-report/latest
# ========================================

@router.get(
    "/projects/{project_id}/health-report/latest",
    response_model=HealthReportResponse,
    summary="获取最新健康度报告",
    description="获取项目最新的资料健康度报告，如果没有报告则返回 404"
)
async def get_latest_health_report(
    project_id: str,
    db: AsyncSession = Depends(get_db)
) -> MaterialHealthReport:
    """
    获取项目的最新健康度报告
    
    参数：
    - project_id: 项目唯一标识符
    
    返回：
    - HealthReportResponse: 最新的健康度报告
    
    错误：
    - 404: 项目不存在或没有健康度报告
    """
    # 1. 验证项目是否存在
    await _get_project_or_404(project_id, db)
    
    # 2. 获取最新报告
    report = await get_latest_report(db, project_id)
    
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="项目没有健康度报告，请先执行健康度检查"
        )
    
    return report
```

**Step 2: 验证路由语法**

```bash
cd e:\jianzhi\InsightCopilot\src\backend
python -m py_compile app/api/health_check.py
```

预期：无错误输出

---

## 任务 5: 注册 API 路由和更新模型导入

**Files:**
- Modify: `src/backend/app/main.py`
- Modify: `src/backend/app/models/__init__.py`

**Step 1: 更新 main.py 注册路由**

修改 `src/backend/app/main.py`，取消注释并更新健康度检查路由的注册。

找到以下被注释的代码：
```python
# 第三阶段：健康度检查
# from app.api import health
# app.include_router(health.router, prefix="/api/projects/{project_id}/health-check", tags=["健康度检查"])
```

替换为：
```python
# 第三阶段：健康度检查
from app.api.health_check import router as health_check_router
app.include_router(
    health_check_router,
    prefix="/api",
    tags=["健康度检查"]
)
```

**Step 2: 更新 models/__init__.py**

读取 `src/backend/app/models/__init__.py`，确保导入 `MaterialHealthReport`。

添加：
```python
from app.models.material_health_report import MaterialHealthReport
```

---

## 任务 6: 验证和测试

**Files:**
- Run: 启动后端服务并测试 API

**Step 1: 检查数据库初始化**

确保 `main.py` 中导入了新模型，这样 `init_db()` 才能创建表。

检查 `src/backend/app/main.py` 的导入部分，确保添加：
```python
from app.models.material_health_report import MaterialHealthReport
```

**Step 2: 启动后端服务**

```bash
cd e:\jianzhi\InsightCopilot\src\backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Step 3: 测试 API**

使用 curl 或访问 `http://localhost:8000/docs` 进行测试。

**测试流程：**

1. **创建项目**
```bash
curl -X POST "http://localhost:8000/api/projects" \
  -H "Content-Type: application/json" \
  -d '{"name": "测试项目", "type": "backend_service"}'
```

2. **上传文件**
```bash
curl -X POST "http://localhost:8000/api/projects/{project_id}/files" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@README.md"
```

3. **执行健康度检查**
```bash
curl -X POST "http://localhost:8000/api/projects/{project_id}/health-check"
```

4. **获取最新报告**
```bash
curl "http://localhost:8000/api/projects/{project_id}/health-report/latest"
```

---

## 测试方式汇总

### 单元测试（待实现）

创建 `tests/test_health_check_service.py`：

```python
import pytest
from app.services.health_check_service import HealthCheckService


class TestHealthCheckService:
    """健康度检查服务单元测试"""
    
    def test_calculate_health_score(self):
        """测试健康度评分计算"""
        service = HealthCheckService(None, "test")
        
        # 完全健康
        score = service.calculate_health_score(1.0, 1.0)
        assert score == 100
        
        # 一半健康
        score = service.calculate_health_score(0.5, 0.5)
        assert score == 50
        
        # 解析成功率 80%，文件覆盖 60%
        # 评分 = (0.8 * 0.5 + 0.6 * 0.5) * 100 = 70
        score = service.calculate_health_score(0.8, 0.6)
        assert score == 70
    
    def test_calculate_coverage_score(self):
        """测试文件覆盖度得分计算"""
        service = HealthCheckService(None, "test")
        
        # 全部覆盖
        coverage = {
            "readme": {"exists": True, "count": 1},
            "prd": {"exists": True, "count": 2},
            "api_doc": {"exists": True, "count": 1},
            "database_doc": {"exists": True, "count": 1},
            "code_file": {"exists": True, "count": 5},
        }
        score = service.calculate_coverage_score(coverage)
        assert score == 1.0
        
        # 部分覆盖（3/5）
        coverage = {
            "readme": {"exists": True, "count": 1},
            "prd": {"exists": True, "count": 2},
            "api_doc": {"exists": False, "count": 0},
            "database_doc": {"exists": False, "count": 0},
            "code_file": {"exists": True, "count": 5},
        }
        score = service.calculate_coverage_score(coverage)
        assert score == 0.6
    
    def test_analyze_task_suitability(self):
        """测试任务适配度分析"""
        service = HealthCheckService(None, "test")
        
        # 有 README 和 PRD，没有其他
        coverage = {
            "readme": {"exists": True, "count": 1},
            "prd": {"exists": True, "count": 2},
            "api_doc": {"exists": False, "count": 0},
            "database_doc": {"exists": False, "count": 0},
            "code_file": {"exists": False, "count": 0},
        }
        
        supported, risky = service.analyze_task_suitability(coverage)
        
        # project_overview 需要 readme + prd → 支持
        assert "project_overview" in supported
        
        # basic_module_summary 需要 readme + prd + api_doc → 风险
        assert "basic_module_summary" in risky
```

### 手动测试

1. 访问 Swagger UI: `http://localhost:8000/docs`
2. 使用界面测试各个 API 端点
3. 验证响应格式符合预期

---

## 完成后输出清单

### 1. 修改文件列表

**创建的文件：**
- `src/backend/app/models/material_health_report.py`
- `src/backend/app/schemas/material_health_report.py`
- `src/backend/app/services/health_check_service.py`
- `src/backend/app/api/health_check.py`
- `docs/plans/2026-04-30-material-health-report.md`

**修改的文件：**
- `src/backend/app/models/__init__.py`
- `src/backend/app/main.py`

### 2. 模型字段说明

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | 报告唯一标识符（UUID） |
| project_id | string | 所属项目 ID（外键） |
| health_score | integer | 0-100 健康度评分 |
| parse_success_rate | float | 解析成功率（0.0-1.0） |
| file_coverage | json | 文件类型覆盖情况 |
| missing_materials | json | 缺失的关键文件类型列表 |
| supported_tasks | json | 当前资料支持的分析任务列表 |
| risky_tasks | json | 当前资料不适合的分析任务列表 |
| recommendation | text | 系统建议文本 |
| created_at | datetime | 创建时间 |

### 3. API 示例

**POST /api/projects/{project_id}/health-check**

请求：
```bash
curl -X POST "http://localhost:8000/api/projects/{project_id}/health-check"
```

响应：
```json
{
  "report_id": "550e8400-e29b-41d4-a716-446655440000",
  "project_id": "project-123",
  "health_score": 62,
  "parse_success_rate": 0.86,
  "file_coverage": {
    "readme": {"exists": true, "count": 1},
    "prd": {"exists": true, "count": 2},
    "api_doc": {"exists": false, "count": 0},
    "database_doc": {"exists": false, "count": 0},
    "code_file": {"exists": true, "count": 5}
  },
  "missing_materials": ["api_doc", "database_doc"],
  "supported_tasks": ["project_overview", "basic_module_summary"],
  "risky_tasks": ["call_chain_analysis", "database_analysis", "risk_analysis"],
  "recommendation": "当前资料支持项目背景理解和基础模块梳理...",
  "created_at": "2026-04-30T12:00:00Z"
}
```

**GET /api/projects/{project_id}/health-report/latest**

请求：
```bash
curl "http://localhost:8000/api/projects/{project_id}/health-report/latest"
```

响应：同上

### 4. 数据保存方式

- 数据存储在 SQLite 数据库的 `material_health_reports` 表中
- 使用 SQLAlchemy ORM 进行操作
- `file_coverage`、`missing_materials`、`supported_tasks`、`risky_tasks` 字段使用 JSON 格式存储
- `created_at` 使用数据库服务器时间

### 5. 测试方式

1. **Swagger UI**: 访问 `http://localhost:8000/docs` 进行交互式测试
2. **curl 命令**: 使用命令行发送 HTTP 请求
3. **Python 脚本**: 编写测试脚本调用 API
4. **单元测试**: 运行 `pytest` 执行单元测试

---

## 执行选择

计划已保存到 `docs/plans/2026-04-30-material-health-report.md`。两种执行选项：

**1. Subagent-Driven (当前会话)** - 我在当前会话中逐个任务执行，每完成一个任务进行代码审查，快速迭代

**2. Parallel Session (独立会话)** - 打开新会话使用 executing-plans skill，批量执行带检查点

您选择哪种方式？
