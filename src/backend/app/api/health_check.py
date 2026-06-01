# ========================================
# Project Insight Copilot v0.2
# 健康度检查 API 路由
# ========================================
# 实现资料健康度检查的 API 端点
# ========================================

from typing import Optional, Dict, List, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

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


# ========================================
# GET /api/projects/{project_id}/file-types-stats
# ========================================

@router.get(
    "/projects/{project_id}/file-types-stats",
    summary="获取文件类型分布统计",
    description="获取项目中各文件类型的数量分布统计，用于可视化展示"
)
async def get_file_types_stats(
    project_id: str,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    获取项目文件类型分布统计
    
    统计项目中各文件扩展名的数量分布，返回格式：
    {
        "project_id": "...",
        "total_files": 10,
        "file_types": [
            {"file_type": ".md", "count": 5, "percentage": 50.0},
            {"file_type": ".py", "count": 3, "percentage": 30.0},
            ...
        ]
    }
    
    参数：
    - project_id: 项目唯一标识符
    
    返回：
    - 包含文件类型统计的字典
    
    错误：
    - 404: 项目不存在
    """
    # 1. 验证项目是否存在
    await _get_project_or_404(project_id, db)
    
    # 2. 导入 FileAsset（延迟导入避免循环依赖）
    from app.models.file_asset import FileAsset
    
    # 3. 查询所有文件并按类型分组统计
    query = select(
        FileAsset.file_type,
        func.count(FileAsset.id).label("count")
    ).where(
        FileAsset.project_id == project_id
    ).group_by(
        FileAsset.file_type
    ).order_by(
        func.count(FileAsset.id).desc()
    )
    
    result = await db.execute(query)
    rows = result.all()
    
    # 4. 计算总数和百分比
    total_files = sum(row.count for row in rows)
    
    file_types: List[Dict[str, Any]] = []
    for row in rows:
        file_type = row.file_type or "unknown"
        count = row.count
        percentage = round((count / total_files * 100), 1) if total_files > 0 else 0.0
        
        file_types.append({
            "file_type": f".{file_type}" if file_type != "unknown" else "unknown",
            "count": count,
            "percentage": percentage
        })
    
    # 5. 返回统计结果
    return {
        "project_id": project_id,
        "total_files": total_files,
        "file_types": file_types
    }
