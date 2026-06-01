# ========================================
# Project Insight Copilot v0.2
# 检索 API 路由
# ========================================
# 实现基于向量的语义检索
# 包含：POST /api/projects/{project_id}/search
#       GET /api/projects/{project_id}/chunks
# ========================================

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.models.project import Project
from app.models.document_chunk import DocumentChunk
from app.schemas.search import (
    SearchRequest,
    SearchResponse,
    SearchResultItem,
    ChunkListResponse,
    ChunkListItem,
)

# 创建路由
router = APIRouter()


# ========================================
# 检索接口
# ========================================

@router.post(
    "/projects/{project_id}/search",
    response_model=SearchResponse,
    summary="语义检索",
    description="在项目知识库中进行语义相似度检索，支持 TopK 参数和相似度阈值"
)
async def semantic_search(
    project_id: str,
    request: SearchRequest,
    db: AsyncSession = Depends(get_db)
) -> SearchResponse:
    """
    语义检索
    
    流程：
    1. 验证项目存在
    2. 将查询文本向量化
    3. 在向量库中检索相似片段
    4. 应用相似度阈值过滤
    5. 处理资料不足的情况
    6. 返回结果
    
    参数：
    - project_id: 项目 ID
    - request: SearchRequest，包含 query, top_k, min_similarity_threshold
    
    返回：
    - SearchResponse，包含 results, total, sufficient, message, reason
    """
    # 1. 验证项目存在
    project_query = select(Project).where(Project.id == project_id, Project.status != "deleted")
    result = await db.execute(project_query)
    project = result.scalar_one_or_none()
    
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"项目不存在或已删除: {project_id}"
        )
    
    # 2. 导入服务（延迟导入避免循环依赖）
    from app.services.embedding import create_embedding_service
    from app.services.vector_store import create_vector_store
    
    try:
        # 3. 生成查询向量
        embedding_service = create_embedding_service()
        embed_result = embedding_service.embed_query_sync(request.query)
        
        if not embed_result.success or not embed_result.embeddings:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"查询向量化失败: {embed_result.error_message}"
            )
        
        query_embedding = embed_result.embeddings[0]
        
        # 4. 向量检索（使用 top_k 作为请求数量，后续过滤）
        vector_store = create_vector_store()
        search_results = vector_store.search(
            query_embedding=query_embedding,
            n_results=request.top_k,
            project_id=project_id
        )
        
        # 5. 应用相似度阈值过滤
        filtered_results: List[SearchResultItem] = []
        
        for r in search_results:
            # 检查是否满足相似度阈值
            if r.score >= request.min_similarity_threshold:
                # 转换为 SearchResultItem
                item = SearchResultItem.from_vector_result(
                    vector_id=r.id,
                    content=r.content,
                    score=r.score,
                    metadata=r.metadata
                )
                filtered_results.append(item)
        
        # 6. 判断是否资料不足
        sufficient = True
        message = None
        reason = None
        
        if len(filtered_results) == 0:
            sufficient = False
            message = "当前资料不足以回答该问题，请补充相关文档。"
            
            # 判断原因
            if len(search_results) == 0:
                # 向量库中没有匹配的结果
                reason = "no_matching_chunks"
            else:
                # 有结果但都低于阈值
                reason = "below_similarity_threshold"
        
        # 7. 返回响应
        return SearchResponse(
            query=request.query,
            results=filtered_results,
            total=len(filtered_results),
            sufficient=sufficient,
            message=message,
            reason=reason
        )
        
    except HTTPException:
        # 已经处理过的异常，直接抛出
        raise
    except Exception as e:
        # 其他异常
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"检索失败: {str(e)}"
        )


# ========================================
# 获取切片列表接口
# ========================================

@router.get(
    "/projects/{project_id}/chunks",
    response_model=ChunkListResponse,
    summary="获取项目切片列表",
    description="获取项目下所有文档切片（用于调试和展示），支持按文件过滤和分页"
)
async def get_chunks(
    project_id: str,
    file_id: Optional[str] = Query(None, description="按文件 ID 过滤（可选）"),
    skip: int = Query(0, ge=0, description="跳过的数量（分页）"),
    limit: int = Query(50, ge=1, le=500, description="返回的最大数量（分页）"),
    db: AsyncSession = Depends(get_db)
) -> ChunkListResponse:
    """
    获取项目下的文档切片列表
    
    流程：
    1. 验证项目存在
    2. 构建查询（可选按 file_id 过滤）
    3. 分页查询
    4. 统计总数
    5. 返回结果
    
    参数：
    - project_id: 项目 ID
    - file_id: 可选，按文件过滤
    - skip: 分页跳过数量
    - limit: 分页限制数量
    
    返回：
    - ChunkListResponse，包含 chunks, total, skip, limit
    """
    # 1. 验证项目存在
    project_query = select(Project).where(Project.id == project_id, Project.status != "deleted")
    result = await db.execute(project_query)
    project = result.scalar_one_or_none()
    
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"项目不存在或已删除: {project_id}"
        )
    
    # 2. 构建查询
    chunks_query = select(DocumentChunk).where(
        DocumentChunk.project_id == project_id
    )
    
    # 可选按文件过滤
    if file_id:
        chunks_query = chunks_query.where(DocumentChunk.file_id == file_id)
    
    # 3. 排序和分页
    chunks_query = chunks_query.order_by(
        DocumentChunk.file_id,
        DocumentChunk.chunk_index
    ).offset(skip).limit(limit)
    
    chunks_result = await db.execute(chunks_query)
    chunks = chunks_result.scalars().all()
    
    # 4. 统计总数
    count_query = select(func.count()).select_from(
        select(DocumentChunk).where(
            DocumentChunk.project_id == project_id
        ).where(
            DocumentChunk.file_id == file_id if file_id else True
        ).subquery()
    )
    
    # 重新构建 count 查询
    count_base = select(DocumentChunk).where(DocumentChunk.project_id == project_id)
    if file_id:
        count_base = count_base.where(DocumentChunk.file_id == file_id)
    
    count_query = select(func.count()).select_from(count_base.subquery())
    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0
    
    # 5. 转换为响应格式
    chunk_items = [ChunkListItem.from_document_chunk(chunk) for chunk in chunks]
    
    return ChunkListResponse(
        chunks=chunk_items,
        total=total,
        skip=skip,
        limit=limit
    )
