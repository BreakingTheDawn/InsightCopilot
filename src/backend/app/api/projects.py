# ========================================
# Project Insight Copilot v0.2
# 项目管理 API 路由
# ========================================
# 实现项目的 CRUD 操作
# ========================================

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.models.project import Project
from app.schemas.project import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    ProjectListResponse,
)

# 创建路由
router = APIRouter()


# ========================================
# 创建项目
# ========================================

@router.post(
    "",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建项目",
    description="创建一个新的项目，用于管理文件和分析任务"
)
async def create_project(
    project_data: ProjectCreate,
    db: AsyncSession = Depends(get_db)
) -> Project:
    """
    创建新项目
    
    - **name**: 项目名称（必填）
    - **type**: 项目类型（可选）
    - **analysis_goals**: 分析目标列表（可选）
    - **user_role**: 用户角色（可选）
    - **description**: 项目描述（可选）
    
    返回创建的项目详情
    """
    # 创建 Project 实例
    project = Project(
        name=project_data.name,
        type=project_data.type,
        analysis_goals=project_data.analysis_goals,
        user_role=project_data.user_role,
        description=project_data.description,
        status="active"
    )
    
    # 添加到数据库
    db.add(project)
    await db.commit()
    await db.refresh(project)
    
    return project


# ========================================
# 获取项目列表
# ========================================

@router.get(
    "",
    response_model=ProjectListResponse,
    summary="获取项目列表",
    description="获取所有活跃项目的列表，支持分页"
)
async def get_projects(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
) -> ProjectListResponse:
    """
    获取项目列表
    
    - **skip**: 跳过的数量（用于分页）
    - **limit**: 返回的最大数量（用于分页）
    - **status**: 按状态过滤（可选）
    
    返回项目列表和总数
    """
    # 构建查询
    query = select(Project)
    
    # 按状态过滤
    if status:
        query = query.where(Project.status == status)
    else:
        # 默认只返回活跃项目
        query = query.where(Project.status == "active")
    
    # 统计总数
    count_query = select(func.count()).select_from(query.subquery())
    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0
    
    # 分页查询
    query = query.offset(skip).limit(limit).order_by(Project.created_at.desc())
    result = await db.execute(query)
    projects = result.scalars().all()
    
    return ProjectListResponse(
        projects=list(projects),
        total=total
    )


# ========================================
# 获取项目详情
# ========================================

@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="获取项目详情",
    description="根据项目 ID 获取项目详细信息"
)
async def get_project(
    project_id: str,
    db: AsyncSession = Depends(get_db)
) -> Project:
    """
    获取项目详情
    
    - **project_id**: 项目唯一标识符
    
    返回项目详情，如果项目不存在则返回 404
    """
    query = select(Project).where(Project.id == project_id)
    result = await db.execute(query)
    project = result.scalar_one_or_none()
    
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"项目不存在: {project_id}"
        )
    
    return project


# ========================================
# 更新项目
# ========================================

@router.patch(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="更新项目",
    description="更新项目的部分信息"
)
async def update_project(
    project_id: str,
    project_data: ProjectUpdate,
    db: AsyncSession = Depends(get_db)
) -> Project:
    """
    更新项目
    
    - **project_id**: 项目唯一标识符
    - **project_data**: 要更新的字段
    
    返回更新后的项目详情
    """
    # 获取现有项目
    query = select(Project).where(Project.id == project_id)
    result = await db.execute(query)
    project = result.scalar_one_or_none()
    
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"项目不存在: {project_id}"
        )
    
    # 更新提供的字段
    update_data = project_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(project, key, value)
    
    # 保存更改
    await db.commit()
    await db.refresh(project)
    
    return project


# ========================================
# 删除项目（软删除）
# ========================================

@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除项目",
    description="删除项目（软删除，将状态标记为 deleted）"
)
async def delete_project(
    project_id: str,
    db: AsyncSession = Depends(get_db)
) -> None:
    """
    删除项目
    
    - **project_id**: 项目唯一标识符
    
    采用软删除方式，将项目状态标记为 deleted
    """
    # 获取现有项目
    query = select(Project).where(Project.id == project_id)
    result = await db.execute(query)
    project = result.scalar_one_or_none()
    
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"项目不存在: {project_id}"
        )
    
    # 软删除：将状态标记为 deleted
    project.status = "deleted"
    
    # 保存更改
    await db.commit()
