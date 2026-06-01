# ========================================
# Project Insight Copilot v0.2
# Health Check Service
# ========================================
# 资料健康度检查计算服务
# 基于客观统计计算健康度评分，不依赖大模型
# ========================================

import logging
from typing import Dict, Any, List, Tuple, Optional
from dataclasses import dataclass
import re

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.models.file_asset import FileAsset
from app.models.material_health_report import MaterialHealthReport
from app.models.document_chunk import DocumentChunk


# ========================================
# 日志配置
# ========================================
logger = logging.getLogger(__name__)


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
        "key": "risk_handover_check",
        "display_name": "风险与交接检查",
        "required_files": ["readme", "prd", "api_doc", "code_file"]
    },
    {
        "key": "call_chain_analysis",
        "display_name": "调用链分析",
        "required_files": ["code_file", "api_doc"]
    }
]

# 评分权重
# 总分 = 解析成功率 × 30% + 文件覆盖度 × 40% + 内容结构完整度 × 30%
PARSE_SUCCESS_WEIGHT = 0.3  # 解析成功率权重
FILE_COVERAGE_WEIGHT = 0.4  # 文件覆盖度权重
CONTENT_STRUCTURE_WEIGHT = 0.3  # 内容结构完整度权重

# 内容结构完整度检测关键词
# 用于检测文档中是否包含标题、模块说明、流程说明
STRUCTURE_KEYWORDS = {
    "title": [
        "#", "##", "###", "标题", "项目名称", "产品名称", "project", "Project",
        "一、", "二、", "三、", "1.", "2.", "3."
    ],
    "module": [
        "模块", "module", "Module", "组件", "component", "Component",
        "功能", "function", "Function", "核心模块", "系统架构",
        "模块说明", "功能模块", "业务模块", "技术模块"
    ],
    "flow": [
        "流程", "flow", "Flow", "时序", "sequence", "Sequence",
        "调用链", "数据流", "数据流程", "业务流程", "处理流程",
        "流程图", "时序图", "用例流程", "交互流程", "请求流程"
    ]
}


@dataclass
class HealthCheckResult:
    """
    健康度检查结果
    """
    health_score: int
    parse_success_rate: float
    file_coverage: Dict[str, Any]
    content_structure: Dict[str, Any]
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
    3. 分析内容结构完整度
    4. 计算健康度评分
    5. 判断任务适配度
    6. 生成系统建议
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
        self._chunks: Optional[List[DocumentChunk]] = None
    
    async def _get_project_files(self) -> List[FileAsset]:
        """
        获取项目的所有文件（缓存）
        """
        if self._files is None:
            query = select(FileAsset).where(FileAsset.project_id == self.project_id)
            result = await self.db.execute(query)
            self._files = result.scalars().all()
        return self._files
    
    async def _get_project_chunks(self) -> List[DocumentChunk]:
        """
        获取项目的所有文档切片（缓存）
        用于分析内容结构完整度
        """
        if self._chunks is None:
            query = select(DocumentChunk).where(DocumentChunk.project_id == self.project_id)
            result = await self.db.execute(query)
            self._chunks = result.scalars().all()
        return self._chunks
    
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
    
    async def calculate_content_structure(self) -> Dict[str, Any]:
        """
        计算内容结构完整度
        
        基于 DocumentChunk 分析文档内容结构：
        1. 是否有标题（section_title 存在或内容中包含标题关键词）
        2. 是否有模块说明（内容中包含模块/组件/功能相关关键词）
        3. 是否有流程说明（内容中包含流程/时序/调用链相关关键词）
        
        返回：
        - 包含各维度检测结果和完整度得分的字典
        """
        chunks = await self._get_project_chunks()
        
        # 初始化检测结果
        result = {
            "has_title": False,
            "has_module": False,
            "has_flow": False,
            "title_count": 0,
            "module_count": 0,
            "flow_count": 0,
            "score": 0.0
        }
        
        if not chunks:
            return result
        
        # 遍历所有切片，检测结构关键词
        for chunk in chunks:
            # 检查标题（section_title 或内容中的标题关键词）
            if chunk.section_title:
                result["has_title"] = True
                result["title_count"] += 1
            else:
                # 检查内容中是否包含标题关键词
                for keyword in STRUCTURE_KEYWORDS["title"]:
                    if keyword in chunk.content:
                        result["has_title"] = True
                        result["title_count"] += 1
                        break
            
            # 检查模块说明关键词
            for keyword in STRUCTURE_KEYWORDS["module"]:
                if keyword in chunk.content:
                    result["has_module"] = True
                    result["module_count"] += 1
                    break
            
            # 检查流程说明关键词
            for keyword in STRUCTURE_KEYWORDS["flow"]:
                if keyword in chunk.content:
                    result["has_flow"] = True
                    result["flow_count"] += 1
                    break
        
        # 计算内容结构完整度得分
        # 每个维度占 1/3，存在则得满分，不存在得 0 分
        dimensions = 0
        if result["has_title"]:
            dimensions += 1
        if result["has_module"]:
            dimensions += 1
        if result["has_flow"]:
            dimensions += 1
        
        result["score"] = dimensions / 3.0
        
        return result
    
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
        coverage_score: float,
        content_structure_score: float
    ) -> int:
        """
        计算健康度评分
        
        健康度评分 = (解析成功率 × 30% + 文件覆盖度 × 40% + 内容结构完整度 × 30%) × 100
        
        参数：
        - parse_success_rate: 解析成功率（0.0-1.0）
        - coverage_score: 文件覆盖度得分（0.0-1.0）
        - content_structure_score: 内容结构完整度得分（0.0-1.0）
        
        返回：
        - 0-100 的整数评分
        """
        score = (
            parse_success_rate * PARSE_SUCCESS_WEIGHT +
            coverage_score * FILE_COVERAGE_WEIGHT +
            content_structure_score * CONTENT_STRUCTURE_WEIGHT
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
        risky_tasks: List[str],
        content_structure: Dict[str, Any]
    ) -> str:
        """
        生成系统建议文本
        
        根据健康度评分、缺失资料、任务适配度、内容结构生成建议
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
            parts.append(f"部分文件解析失败（成功率 {parse_success_rate*100:.0f}%），可能影响分析结果的完整性。")
        
        # 内容结构说明
        structure_issues = []
        if not content_structure.get("has_title", False):
            structure_issues.append("缺少标题结构")
        if not content_structure.get("has_module", False):
            structure_issues.append("缺少模块说明")
        if not content_structure.get("has_flow", False):
            structure_issues.append("缺少流程说明")
        
        if structure_issues:
            parts.append(f"文档结构检测发现：{'、'.join(structure_issues)}。建议完善文档结构。")
        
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
        logger.info(f"开始执行健康度检查，项目 ID: {self.project_id}")
        
        # 1. 计算解析成功率
        parse_success_rate = await self.calculate_parse_success_rate()
        logger.debug(f"解析成功率: {parse_success_rate * 100:.1f}%")
        
        # 2. 计算文件覆盖度
        file_coverage, missing_materials = await self.calculate_file_coverage()
        logger.debug(f"文件覆盖度: {file_coverage}, 缺失资料: {missing_materials}")
        
        # 3. 计算文件覆盖度得分
        coverage_score = self.calculate_coverage_score(file_coverage)
        logger.debug(f"文件覆盖度得分: {coverage_score * 100:.1f}%")
        
        # 4. 计算内容结构完整度
        content_structure = await self.calculate_content_structure()
        content_structure_score = content_structure.get("score", 0.0)
        logger.debug(f"内容结构得分: {content_structure_score * 100:.1f}%")
        
        # 5. 计算健康度评分
        health_score = self.calculate_health_score(
            parse_success_rate=parse_success_rate,
            coverage_score=coverage_score,
            content_structure_score=content_structure_score
        )
        logger.info(f"健康度评分计算完成: {health_score}/100")
        
        # 6. 分析任务适配度
        supported_tasks, risky_tasks = self.analyze_task_suitability(file_coverage)
        logger.debug(f"支持的任务: {supported_tasks}, 高风险任务: {risky_tasks}")
        
        # 7. 生成建议
        recommendation = self.generate_recommendation(
            health_score=health_score,
            parse_success_rate=parse_success_rate,
            missing_materials=missing_materials,
            supported_tasks=supported_tasks,
            risky_tasks=risky_tasks,
            content_structure=content_structure
        )
        
        logger.info(f"健康度检查完成，项目 ID: {self.project_id}, 评分: {health_score}")
        
        return HealthCheckResult(
            health_score=health_score,
            parse_success_rate=parse_success_rate,
            file_coverage=file_coverage,
            content_structure=content_structure,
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
        logger.info(f"开始创建健康度报告，项目 ID: {self.project_id}")
        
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
        
        logger.info(f"健康度报告创建成功，报告 ID: {report.id}, 评分: {result.health_score}")
        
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
    logger.info(f"调用健康度检查便捷函数，项目 ID: {project_id}")
    
    try:
        service = HealthCheckService(db, project_id)
        result = await service.run_check()
        report = await service.create_report(result)
        return report
    except Exception as e:
        logger.error(f"健康度检查执行失败，项目 ID: {project_id}, 错误: {str(e)}", exc_info=True)
        raise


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
