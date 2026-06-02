# ========================================
# Project Insight Copilot v0.2
# 文件管理 API 路由
# ========================================
# 实现文件的上传、列表、删除操作
# 子阶段 A：只实现文件上传、保存、列表展示
# 不实现：文档解析、切片、Embedding、向量库
# ========================================

import os
import ntpath
import tempfile
import aiofiles
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    UploadFile,
    File,
    Query,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete

from app.database import get_db
from app.config import get_settings
from app.file_contract import resolve_contained_upload_path
from app.models.project import Project
from app.models.file_asset import FileAsset
from app.schemas.file_asset import (
    FileAssetResponse,
    FileAssetListResponse,
    UploadPolicyResponse,
    FileUploadResponse,
    FileDeleteResponse,
    ProjectIndexResponse,
    FailedFileInfo,
)

# 获取配置
settings = get_settings()

# 创建路由
router = APIRouter()

# ========================================
# 辅助函数
# ========================================

UPLOAD_CHUNK_SIZE_BYTES = 1024 * 1024


@dataclass(frozen=True)
class _StoredUpload:
    """Filesystem result returned after an upload is atomically finalized."""

    file_name: str
    file_size: int
    storage_path: str


def _get_allowed_extensions() -> List[str]:
    """
    从配置读取允许上传的文件扩展名
    """
    return [extension.lower() for extension in settings.ALLOWED_FILE_TYPES]


def _get_file_extension(filename: str) -> str:
    """
    获取文件扩展名（小写）
    """
    return os.path.splitext(filename)[1].lower()


def _is_allowed_file(filename: str, content_type: Optional[str] = None) -> bool:
    """
    检查文件是否允许上传
    
    参数：
    - filename: 文件名
    - content_type: MIME 类型（可选）
    
    返回：
    - 是否允许上传
    """
    # 以扩展名为准，避免浏览器 MIME 类型差异导致契约不一致
    ext = _get_file_extension(filename)
    return ext in _get_allowed_extensions()


def _get_file_type_from_extension(filename: str) -> Optional[str]:
    """
    从文件扩展名推断文件类型
    
    返回：
    - 配置允许的扩展名（不含点号）或 None
    """
    ext = _get_file_extension(filename)
    if ext not in _get_allowed_extensions():
        return None
    return ext.lstrip(".")


def _require_contained_path(path: Path, directory: Path) -> Path:
    """Resolve a path and reject any value outside its intended directory."""
    try:
        return resolve_contained_upload_path(path, directory)
    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="文件存储路径无效",
        ) from exc


def _sanitize_upload_filename(filename: str) -> str:
    """Accept plain basenames only; reject traversal and platform-specific paths."""
    if not filename or filename in {".", ".."}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="文件名不能为空或点路径",
        )

    drive, _ = ntpath.splitdrive(filename)
    if drive or "/" in filename or "\\" in filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="文件名不能包含路径信息",
        )

    return filename


def _ensure_upload_dir(project_id: str) -> Path:
    """
    确保项目的上传目录存在
    
    参数：
    - project_id: 项目 ID
    
    返回：
    - 目录路径
    """
    # 项目目录本身也要经过 containment 校验，避免未来接入非 UUID ID 时退化。
    upload_root = Path(settings.UPLOAD_DIR).resolve()
    upload_dir = _require_contained_path(upload_root / project_id, upload_root)
    upload_dir.mkdir(parents=True, exist_ok=True)
    return upload_dir


def _get_max_file_size_bytes() -> int:
    """
    获取最大文件大小（字节）
    """
    return settings.MAX_FILE_SIZE_MB * 1024 * 1024


def _resolve_storage_path(upload_dir: Path, filename: str) -> Path:
    """Atomically reserve a contained final path and suffix collisions deterministically."""
    base_name = _sanitize_upload_filename(filename)
    storage_path = _require_contained_path(upload_dir / base_name, upload_dir)
    counter = 1

    while True:
        try:
            # O_EXCL turns candidate selection into one atomic filesystem operation.
            file_descriptor = os.open(
                storage_path,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                0o600,
            )
        except FileExistsError:
            name, extension = os.path.splitext(base_name)
            storage_path = _require_contained_path(
                upload_dir / f"{name}_{counter}{extension}",
                upload_dir,
            )
            counter += 1
            continue

        os.close(file_descriptor)
        return storage_path


async def _store_upload(file: UploadFile, upload_dir: Path) -> _StoredUpload:
    """Stream one upload to a temporary file, enforce limits, then finalize it."""
    filename = _sanitize_upload_filename(file.filename)
    resolved_upload_dir = Path(upload_dir).resolve()
    resolved_upload_dir.mkdir(parents=True, exist_ok=True)
    file_descriptor, temp_name = tempfile.mkstemp(
        prefix=".upload-",
        suffix=".tmp",
        dir=str(resolved_upload_dir),
    )
    os.close(file_descriptor)
    temp_path = _require_contained_path(Path(temp_name), resolved_upload_dir)
    file_size = 0

    try:
        async with aiofiles.open(temp_path, "wb") as temp_file:
            while chunk := await file.read(UPLOAD_CHUNK_SIZE_BYTES):
                file_size += len(chunk)
                if file_size > _get_max_file_size_bytes():
                    raise HTTPException(
                        status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                        detail=f"文件大小超过限制。最大允许: {settings.MAX_FILE_SIZE_MB} MB",
                    )
                await temp_file.write(chunk)

        if file_size == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="文件不能为空",
            )

        storage_path = _resolve_storage_path(resolved_upload_dir, filename)
        try:
            # The destination is our atomically reserved placeholder, so replacement
            # cannot overwrite another upload selected by a concurrent worker.
            os.replace(temp_path, storage_path)
        except Exception:
            storage_path.unlink(missing_ok=True)
            raise

        return _StoredUpload(
            file_name=storage_path.name,
            file_size=file_size,
            storage_path=str(storage_path),
        )
    except Exception:
        temp_path.unlink(missing_ok=True)
        raise


def _cleanup_stored_uploads(stored_uploads: List[_StoredUpload]) -> None:
    """Remove finalized files whose database records could not be committed."""
    for stored_upload in stored_uploads:
        try:
            storage_path = _require_contained_path(
                Path(stored_upload.storage_path),
                Path(settings.UPLOAD_DIR),
            )
            storage_path.unlink(missing_ok=True)
        except (HTTPException, OSError):
            # Cleanup is best effort; never broaden deletion outside UPLOAD_DIR.
            pass


def _build_file_asset(project_id: str, stored_upload: _StoredUpload) -> FileAsset:
    """Create the database record for one finalized upload."""
    return FileAsset(
        project_id=project_id,
        file_name=stored_upload.file_name,
        file_type=_get_file_type_from_extension(stored_upload.file_name),
        file_size=stored_upload.file_size,
        storage_path=stored_upload.storage_path,
        parse_status="uploaded",
        chunk_count=0,
    )


# ========================================
# 获取项目（供其他路由使用的辅助函数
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
    - HTTPException: 404 如果项目不存在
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
# 上传策略
# ========================================

@router.get(
    "/files/upload-policy",
    response_model=UploadPolicyResponse,
    summary="获取上传策略",
    description="返回后端运行时允许的文件扩展名和单文件大小限制",
)
async def get_upload_policy() -> UploadPolicyResponse:
    """Expose the runtime upload contract to clients."""
    return UploadPolicyResponse(
        allowed_extensions=_get_allowed_extensions(),
        max_file_size_mb=settings.MAX_FILE_SIZE_MB,
    )


# ========================================
# 上传文件
# ========================================

@router.post(
    "/projects/{project_id}/files",
    response_model=FileUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="上传文件",
    description="上传文件到指定项目，支持配置允许的文档与文本源码格式"
)
async def upload_file(
    project_id: str,
    file: UploadFile = File(..., description="要上传的文件"),
    db: AsyncSession = Depends(get_db)
) -> FileAsset:
    """
    上传文件到项目
    
    - **project_id**: 项目唯一标识符
    - **file**: 要上传的文件（multipart/form-data 格式）
    
    支持的文件类型：
    - .md - Markdown 文档
    - .txt - 纯文本
    - .pdf - PDF 文档
    - .docx - Word 文档
    - 文本源码 - .py, .js, .ts, .tsx, .jsx, .json, .yaml, .yml
    
    返回上传的文件信息
    """
    # 验证项目是否存在
    project = await _get_project_or_404(project_id, db)
    
    # 验证文件名，禁止客户端将任何路径信息带入存储路径。
    filename = _sanitize_upload_filename(file.filename)
    
    # 验证文件类型
    if not _is_allowed_file(filename, file.content_type):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的文件类型。仅支持: {', '.join(_get_allowed_extensions())}"
        )
    
    # 流式写入同目录临时文件，并在成功后原子移动到最终路径。
    upload_dir = _ensure_upload_dir(project_id)
    stored_upload = await _store_upload(file, upload_dir)
    
    # 创建并提交 FileAsset 记录。落盘后的任何数据库异常都要删除孤立文件。
    try:
        file_asset = _build_file_asset(project_id, stored_upload)
        db.add(file_asset)
        await db.commit()
    except Exception:
        _cleanup_stored_uploads([stored_upload])
        raise
    await db.refresh(file_asset)
    
    return file_asset


# ========================================
# 批量上传文件
# ========================================

@router.post(
    "/projects/{project_id}/files/batch",
    response_model=List[FileUploadResponse],
    status_code=status.HTTP_201_CREATED,
    summary="批量上传文件",
    description="一次上传多个文件到指定项目"
)
async def upload_files_batch(
    project_id: str,
    files: List[UploadFile] = File(..., description="要上传的文件列表"),
    db: AsyncSession = Depends(get_db)
) -> List[FileAsset]:
    """
    批量上传文件到项目
    
    - **project_id**: 项目唯一标识符
    - **files**: 要上传的文件列表
    
    返回上传成功的文件列表
    """
    # 验证项目是否存在
    await _get_project_or_404(project_id, db)
    
    uploaded_files: List[FileAsset] = []
    stored_uploads: List[_StoredUpload] = []
    
    try:
        for file in files:
            try:
                # Batch keeps partial success: invalid, empty, and oversized files are skipped.
                filename = _sanitize_upload_filename(file.filename)
                if not _is_allowed_file(filename, file.content_type):
                    continue
                stored_upload = await _store_upload(file, _ensure_upload_dir(project_id))
            except HTTPException:
                continue

            # 先记录已落盘文件，确保后续模型或数据库异常可以清理它。
            stored_uploads.append(stored_upload)
            file_asset = _build_file_asset(project_id, stored_upload)

            db.add(file_asset)
            uploaded_files.append(file_asset)
        
        # 批量提交
        await db.commit()
    except Exception:
        _cleanup_stored_uploads(stored_uploads)
        raise
    
    # 刷新所有上传的文件
    for file_asset in uploaded_files:
        await db.refresh(file_asset)
    
    return uploaded_files


# ========================================
# 获取文件列表
# ========================================

@router.get(
    "/projects/{project_id}/files",
    response_model=FileAssetListResponse,
    summary="获取文件列表",
    description="获取指定项目下的所有文件列表"
)
async def get_files(
    project_id: str,
    skip: int = Query(0, ge=0, description="跳过的数量（分页）"),
    limit: int = Query(100, ge=1, le=1000, description="返回的最大数量（分页）"),
    parse_status: Optional[str] = Query(None, description="按解析状态过滤"),
    file_type: Optional[str] = Query(None, description="按文件类型过滤"),
    db: AsyncSession = Depends(get_db)
) -> FileAssetListResponse:
    """
    获取项目文件列表
    
    - **project_id**: 项目唯一标识符
    - **skip**: 跳过的数量（用于分页）
    - **limit**: 返回的最大数量（用于分页）
    - **parse_status**: 按解析状态过滤（可选）
    - **file_type**: 按文件类型过滤（可选）
    
    返回文件列表和总数
    """
    # 验证项目是否存在
    await _get_project_or_404(project_id, db)
    
    # 构建查询
    query = select(FileAsset).where(FileAsset.project_id == project_id)
    
    # 按解析状态过滤
    if parse_status:
        query = query.where(FileAsset.parse_status == parse_status)
    
    # 按文件类型过滤
    if file_type:
        query = query.where(FileAsset.file_type == file_type)
    
    # 统计总数
    count_query = select(func.count()).select_from(query.subquery())
    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0
    
    # 分页查询
    query = query.offset(skip).limit(limit).order_by(FileAsset.created_at.desc())
    result = await db.execute(query)
    files = result.scalars().all()
    
    return FileAssetListResponse(
        files=list(files),
        total=total
    )


# ========================================
# 获取单个文件详情
# ========================================

@router.get(
    "/files/{file_id}",
    response_model=FileAssetResponse,
    summary="获取文件详情",
    description="根据文件 ID 获取文件详细信息"
)
async def get_file(
    file_id: str,
    db: AsyncSession = Depends(get_db)
) -> FileAsset:
    """
    获取文件详情
    
    - **file_id**: 文件唯一标识符
    
    返回文件详情，如果文件不存在则返回 404
    """
    query = select(FileAsset).where(FileAsset.id == file_id)
    result = await db.execute(query)
    file_asset = result.scalar_one_or_none()
    
    if file_asset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"文件不存在: {file_id}"
        )
    
    return file_asset


# ========================================
# 删除文件
# ========================================

@router.delete(
    "/files/{file_id}",
    response_model=FileDeleteResponse,
    summary="删除文件",
    description="删除文件（同时删除数据库记录和本地文件）"
)
async def delete_file(
    file_id: str,
    db: AsyncSession = Depends(get_db)
) -> FileDeleteResponse:
    """
    删除文件
    
    - **file_id**: 文件唯一标识符
    
    操作：
    1. 从数据库删除 FileAsset 记录
    2. 从本地文件系统删除文件
    
    返回删除结果
    """
    # 查询文件
    query = select(FileAsset).where(FileAsset.id == file_id)
    result = await db.execute(query)
    file_asset = result.scalar_one_or_none()
    
    if file_asset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"文件不存在: {file_id}"
        )
    
    # 历史记录可能含越界路径。数据库记录仍可删除，但不得 unlink 上传根目录外文件。
    try:
        storage_path = _require_contained_path(
            Path(file_asset.storage_path),
            Path(settings.UPLOAD_DIR),
        )
    except HTTPException:
        storage_path = None
    
    # 从数据库删除
    await db.delete(file_asset)
    await db.commit()
    
    # 从本地文件系统删除
    try:
        if storage_path and storage_path.exists():
            storage_path.unlink()
            
            # 如果目录为空，删除目录
            upload_root = Path(settings.UPLOAD_DIR).resolve()
            dir_path = storage_path.parent
            if dir_path != upload_root and dir_path.exists() and not any(dir_path.iterdir()):
                dir_path.rmdir()
    except Exception as e:
        # 文件删除失败不影响数据库操作，记录日志即可
        # 子阶段 A 不引入日志系统，所以直接忽略
        pass
    
    return FileDeleteResponse(
        success=True,
        message="文件删除成功",
        file_id=file_id
    )


# ========================================
# 解析文件
# ========================================

@router.post(
    "/files/{file_id}/parse",
    response_model=FileAssetResponse,
    summary="解析文件",
    description="解析已上传的文件，提取文本内容并切片"
)
async def parse_file(
    file_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    解析文件
    
    流程：
    1. 检查文件是否存在且状态为 uploaded/parsed
    2. 更新状态为 parsing
    3. 调用 DocumentParser 提取文本
    4. 调用 Chunker 切片
    5. 保存 DocumentChunk 记录
    6. 更新状态为 parsed
    """
    # 查询文件
    query = select(FileAsset).where(FileAsset.id == file_id)
    result = await db.execute(query)
    file_asset = result.scalar_one_or_none()
    
    if file_asset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"文件不存在: {file_id}"
        )
    
    # 检查状态：必须是 uploaded 或 failed（允许重试）
    # 如果已经是 parsed/indexed，也允许重新解析
    if file_asset.parse_status not in ["uploaded", "parsed", "failed"]:
        # 当前正在处理中
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"文件正在处理中: {file_asset.parse_status}"
        )

    # 历史数据库记录也必须服从当前上传根目录，禁止解析外部文件。
    storage_path = _require_contained_path(
        Path(file_asset.storage_path),
        Path(settings.UPLOAD_DIR),
    )
    
    # 导入服务（延迟导入避免循环依赖）
    from app.services.document_parser import create_parser
    from app.services.chunker import create_chunker
    from app.models.document_chunk import DocumentChunk
    
    # 更新状态为 parsing
    file_asset.parse_status = "parsing"
    file_asset.error_message = None
    await db.commit()
    
    try:
        # 1. 解析文件
        parser = create_parser()
        parse_result = parser.parse(
            file_path=str(storage_path),
            file_type_hint=file_asset.file_type
        )
        
        if not parse_result.success:
            # 解析失败
            file_asset.parse_status = "failed"
            file_asset.error_message = parse_result.error_message
            await db.commit()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=parse_result.error_message
            )
        
        # 2. 先删除该文件已有的切片（用于重新解析）
        delete_query = delete(DocumentChunk).where(DocumentChunk.file_id == file_id)
        await db.execute(delete_query)
        
        # 3. 切片
        chunker = create_chunker()
        chunks = chunker.chunk(
            content=parse_result.content,
            file_type=file_asset.file_type or "txt",
            metadata=parse_result.metadata
        )
        
        # 4. 保存 DocumentChunk 记录
        for chunk in chunks:
            doc_chunk = DocumentChunk(
                project_id=file_asset.project_id,
                file_id=file_id,
                chunk_index=chunk.index,
                content=chunk.content,
                section_title=chunk.section_title,
                file_path=file_asset.storage_path,
                file_name=file_asset.file_name,
                start_line=chunk.start_line,
                end_line=chunk.end_line,
                # vector_id 留空，索引时再填
            )
            db.add(doc_chunk)
        
        # 5. 更新文件状态和切片数量
        file_asset.parse_status = "parsed"
        file_asset.chunk_count = len(chunks)
        
        await db.commit()
        await db.refresh(file_asset)
        
        return file_asset
        
    except HTTPException:
        # 已经处理过的异常，直接抛出
        raise
    except Exception as e:
        # 其他异常
        file_asset.parse_status = "failed"
        file_asset.error_message = str(e)
        await db.commit()
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"解析失败: {str(e)}"
        )


# ========================================
# 索引文件
# ========================================

@router.post(
    "/files/{file_id}/index",
    response_model=FileAssetResponse,
    summary="索引文件",
    description="将已解析的文件向量化并存入向量库"
)
async def index_file(
    file_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    索引文件
    
    流程：
    1. 检查文件状态必须是 parsed
    2. 更新状态为 indexing
    3. 查询该文件的所有 DocumentChunk
    4. 调用 Embedding 服务生成向量
    5. 存储到 Chroma
    6. 更新 DocumentChunk.vector_id
    7. 更新状态为 indexed
    """
    # 查询文件
    query = select(FileAsset).where(FileAsset.id == file_id)
    result = await db.execute(query)
    file_asset = result.scalar_one_or_none()
    
    if file_asset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"文件不存在: {file_id}"
        )
    
    # 检查状态：必须是 parsed 或 indexed（允许重新索引）
    if file_asset.parse_status not in ["parsed", "indexed", "failed"]:
        if file_asset.parse_status == "uploaded":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="请先解析文件"
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"文件正在处理中: {file_asset.parse_status}"
        )
    
    # 导入服务
    from app.services.embedding import create_embedding_service
    from app.services.vector_store import create_vector_store
    from app.models.document_chunk import DocumentChunk
    
    # 更新状态为 indexing
    file_asset.parse_status = "indexing"
    file_asset.error_message = None
    await db.commit()
    
    try:
        # 1. 查询该文件的所有 DocumentChunk
        chunks_query = select(DocumentChunk).where(
            DocumentChunk.file_id == file_id
        ).order_by(DocumentChunk.chunk_index)
        
        chunks_result = await db.execute(chunks_query)
        doc_chunks = chunks_result.scalars().all()
        
        if not doc_chunks:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="文件没有切片，请先解析"
            )
        
        # 2. 准备数据
        texts = [chunk.content for chunk in doc_chunks]
        metadatas = []
        for chunk in doc_chunks:
            # 构建完整的 metadata，包含所有要求的字段
            # 参考：02_TDD_开发实现版.md 中的 Knowledge Base Service 和 Vector Store 部分
            meta = {
                # 核心标识字段
                "project_id": chunk.project_id,
                "file_id": chunk.file_id,
                "chunk_index": chunk.chunk_index,
                # 文件信息字段
                "file_name": chunk.file_name or "",
                "file_path": chunk.file_path or "",
                "section_title": chunk.section_title or "",
                # 位置字段（可选，使用字符串存储避免 null 过滤问题）
                "start_line": str(chunk.start_line) if chunk.start_line else "",
                "end_line": str(chunk.end_line) if chunk.end_line else "",
                "page_number": "",  # 页码：PDF解析时可提取，其他类型文件留空
            }
            metadatas.append(meta)
        
        # 3. 生成 Embedding（使用同步版本，因为是后台操作）
        embedding_service = create_embedding_service()
        embed_result = embedding_service.embed_documents_sync(texts)
        
        if not embed_result.success:
            file_asset.parse_status = "failed"
            file_asset.error_message = embed_result.error_message
            await db.commit()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=embed_result.error_message
            )
        
        # 4. 先删除向量库中该文件的旧向量
        vector_store = create_vector_store()
        vector_store.delete_by_file(file_id, file_asset.project_id)
        
        # 5. 存储到 Chroma
        add_result = vector_store.add_embeddings(
            embeddings=embed_result.embeddings,
            documents=texts,
            metadatas=metadatas,
            project_id=file_asset.project_id
        )
        
        if not add_result.success:
            file_asset.parse_status = "failed"
            file_asset.error_message = add_result.error_message
            await db.commit()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=add_result.error_message
            )
        
        # 6. 更新 DocumentChunk 的 vector_id
        for i, chunk in enumerate(doc_chunks):
            if i < len(add_result.ids):
                chunk.vector_id = add_result.ids[i]
        
        # 7. 更新文件状态
        file_asset.parse_status = "indexed"
        
        await db.commit()
        await db.refresh(file_asset)
        
        return file_asset
        
    except HTTPException:
        raise
    except Exception as e:
        file_asset.parse_status = "failed"
        file_asset.error_message = str(e)
        await db.commit()
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"索引失败: {str(e)}"
        )


# ========================================
# 批量索引项目所有文件
# ========================================

@router.post(
    "/projects/{project_id}/index-all",
    summary="批量索引项目所有文件",
    description="索引项目下所有已解析但未索引的文件"
)
async def index_all_files(
    project_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    批量索引项目下的所有文件
    
    注意：这是一个简单实现，实际生产中建议使用 BackgroundTasks
    """
    # 验证项目
    query = select(Project).where(Project.id == project_id, Project.status != "deleted")
    result = await db.execute(query)
    project = result.scalar_one_or_none()
    
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"项目不存在或已删除: {project_id}"
        )
    
    # 查询需要索引的文件
    files_query = select(FileAsset).where(
        FileAsset.project_id == project_id,
        FileAsset.parse_status == "parsed"  # 只处理已解析的
    )
    
    files_result = await db.execute(files_query)
    files_to_index = files_result.scalars().all()
    
    if not files_to_index:
        return {
            "message": "没有需要索引的文件",
            "indexed_count": 0,
            "failed_count": 0
        }
    
    # 逐个索引
    indexed_count = 0
    failed_count = 0
    failed_files = []
    
    # 导入服务
    from app.services.embedding import create_embedding_service
    from app.services.vector_store import create_vector_store
    from app.models.document_chunk import DocumentChunk
    
    embedding_service = create_embedding_service()
    vector_store = create_vector_store()
    
    for file_asset in files_to_index:
        try:
            # 更新状态为 indexing
            file_asset.parse_status = "indexing"
            await db.commit()
            
            # 查询该文件的所有 DocumentChunk
            chunks_query = select(DocumentChunk).where(
                DocumentChunk.file_id == file_asset.id
            ).order_by(DocumentChunk.chunk_index)
            
            chunks_result = await db.execute(chunks_query)
            doc_chunks = chunks_result.scalars().all()
            
            if not doc_chunks:
                file_asset.parse_status = "failed"
                file_asset.error_message = "文件没有切片"
                await db.commit()
                failed_count += 1
                failed_files.append({
                    "file_id": file_asset.id,
                    "file_name": file_asset.file_name,
                    "error": "文件没有切片"
                })
                continue
            
            # 准备数据
            texts = [chunk.content for chunk in doc_chunks]
            metadatas = []
            for chunk in doc_chunks:
                # 构建完整的 metadata，包含所有要求的字段
                # 参考：02_TDD_开发实现版.md 中的 Knowledge Base Service 和 Vector Store 部分
                meta = {
                    # 核心标识字段
                    "project_id": chunk.project_id,
                    "file_id": chunk.file_id,
                    "chunk_index": chunk.chunk_index,
                    # 文件信息字段
                    "file_name": chunk.file_name or "",
                    "file_path": chunk.file_path or "",
                    "section_title": chunk.section_title or "",
                    # 位置字段（可选，使用字符串存储避免 null 过滤问题）
                    "start_line": str(chunk.start_line) if chunk.start_line else "",
                    "end_line": str(chunk.end_line) if chunk.end_line else "",
                    "page_number": "",  # 页码：PDF解析时可提取，其他类型文件留空
                }
                metadatas.append(meta)
            
            # 生成 Embedding
            embed_result = embedding_service.embed_documents_sync(texts)
            
            if not embed_result.success:
                file_asset.parse_status = "failed"
                file_asset.error_message = embed_result.error_message
                await db.commit()
                failed_count += 1
                failed_files.append({
                    "file_id": file_asset.id,
                    "file_name": file_asset.file_name,
                    "error": embed_result.error_message
                })
                continue
            
            # 先删除向量库中该文件的旧向量
            vector_store.delete_by_file(file_asset.id, file_asset.project_id)
            
            # 存储到 Chroma
            add_result = vector_store.add_embeddings(
                embeddings=embed_result.embeddings,
                documents=texts,
                metadatas=metadatas,
                project_id=file_asset.project_id
            )
            
            if not add_result.success:
                file_asset.parse_status = "failed"
                file_asset.error_message = add_result.error_message
                await db.commit()
                failed_count += 1
                failed_files.append({
                    "file_id": file_asset.id,
                    "file_name": file_asset.file_name,
                    "error": add_result.error_message
                })
                continue
            
            # 更新 DocumentChunk 的 vector_id
            for i, chunk in enumerate(doc_chunks):
                if i < len(add_result.ids):
                    chunk.vector_id = add_result.ids[i]
            
            # 更新文件状态
            file_asset.parse_status = "indexed"
            
            await db.commit()
            indexed_count += 1
            
        except Exception as e:
            file_asset.parse_status = "failed"
            file_asset.error_message = str(e)
            await db.commit()
            failed_count += 1
            failed_files.append({
                "file_id": file_asset.id,
                "file_name": file_asset.file_name,
                "error": str(e)
            })
    
    return {
        "message": "批量索引完成",
        "indexed_count": indexed_count,
        "failed_count": failed_count,
        "failed_files": failed_files
    }


# ========================================
# 构建项目知识库索引（标准 API）
# ========================================

@router.post(
    "/projects/{project_id}/index",
    response_model=ProjectIndexResponse,
    summary="构建项目知识库索引",
    description="对项目下所有已解析（parsed）的文件进行索引，生成 Embedding 并存入向量数据库"
)
async def index_project(
    project_id: str,
    db: AsyncSession = Depends(get_db)
) -> ProjectIndexResponse:
    """
    构建项目知识库索引
    
    流程：
    1. 验证项目是否存在
    2. 查询所有状态为 parsed 的文件
    3. 逐个文件进行索引：
       - 更新状态为 indexing
       - 生成 Embedding
       - 写入 Chroma 向量库
       - 更新 vector_id
       - 更新状态为 indexed
    4. 返回索引结果统计
    
    状态流转：
    parsed → indexing → indexed (成功)
               ↘
                → failed (失败，记录 error_message)
    """
    # 验证项目
    query = select(Project).where(Project.id == project_id, Project.status != "deleted")
    result = await db.execute(query)
    project = result.scalar_one_or_none()
    
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"项目不存在或已删除: {project_id}"
        )
    
    # 查询需要索引的文件（状态为 parsed）
    files_query = select(FileAsset).where(
        FileAsset.project_id == project_id,
        FileAsset.parse_status == "parsed"
    )
    
    files_result = await db.execute(files_query)
    files_to_index = files_result.scalars().all()
    
    if not files_to_index:
        return ProjectIndexResponse(
            message="没有需要索引的文件",
            indexed_count=0,
            failed_count=0,
            failed_files=[]
        )
    
    # 导入服务（延迟导入避免循环依赖）
    from app.services.embedding import create_embedding_service
    from app.services.vector_store import create_vector_store
    from app.models.document_chunk import DocumentChunk
    
    # 初始化服务
    embedding_service = create_embedding_service()
    vector_store = create_vector_store()
    
    # 统计变量
    indexed_count = 0
    failed_count = 0
    failed_files: List[FailedFileInfo] = []
    
    # 逐个索引文件
    for file_asset in files_to_index:
        try:
            # 1. 更新状态为 indexing
            file_asset.parse_status = "indexing"
            file_asset.error_message = None
            await db.commit()
            
            # 2. 查询该文件的所有 DocumentChunk
            chunks_query = select(DocumentChunk).where(
                DocumentChunk.file_id == file_asset.id
            ).order_by(DocumentChunk.chunk_index)
            
            chunks_result = await db.execute(chunks_query)
            doc_chunks = chunks_result.scalars().all()
            
            if not doc_chunks:
                # 文件没有切片，标记为失败
                file_asset.parse_status = "failed"
                file_asset.error_message = "文件没有切片，请先解析"
                await db.commit()
                failed_count += 1
                failed_files.append(FailedFileInfo(
                    file_id=file_asset.id,
                    file_name=file_asset.file_name,
                    error="文件没有切片，请先解析"
                ))
                continue
            
            # 3. 准备数据
            texts = [chunk.content for chunk in doc_chunks]
            metadatas = []
            for chunk in doc_chunks:
                # 构建完整的 metadata，包含所有要求的字段
                meta = {
                    # 核心标识字段
                    "project_id": chunk.project_id,
                    "file_id": chunk.file_id,
                    "chunk_index": chunk.chunk_index,
                    # 文件信息字段
                    "file_name": chunk.file_name or "",
                    "file_path": chunk.file_path or "",
                    "section_title": chunk.section_title or "",
                    # 位置字段（使用字符串存储避免 null 过滤问题）
                    "start_line": str(chunk.start_line) if chunk.start_line else "",
                    "end_line": str(chunk.end_line) if chunk.end_line else "",
                    "page_number": "",  # 页码：PDF解析时可提取
                }
                metadatas.append(meta)
            
            # 4. 生成 Embedding
            embed_result = embedding_service.embed_documents_sync(texts)
            
            if not embed_result.success:
                file_asset.parse_status = "failed"
                file_asset.error_message = embed_result.error_message
                await db.commit()
                failed_count += 1
                failed_files.append(FailedFileInfo(
                    file_id=file_asset.id,
                    file_name=file_asset.file_name,
                    error=embed_result.error_message
                ))
                continue
            
            # 5. 先删除向量库中该文件的旧向量（用于重新索引）
            vector_store.delete_by_file(file_asset.id, file_asset.project_id)
            
            # 6. 存储到 Chroma
            add_result = vector_store.add_embeddings(
                embeddings=embed_result.embeddings,
                documents=texts,
                metadatas=metadatas,
                project_id=file_asset.project_id
            )
            
            if not add_result.success:
                file_asset.parse_status = "failed"
                file_asset.error_message = add_result.error_message
                await db.commit()
                failed_count += 1
                failed_files.append(FailedFileInfo(
                    file_id=file_asset.id,
                    file_name=file_asset.file_name,
                    error=add_result.error_message
                ))
                continue
            
            # 7. 更新 DocumentChunk 的 vector_id
            for i, chunk in enumerate(doc_chunks):
                if i < len(add_result.ids):
                    chunk.vector_id = add_result.ids[i]
            
            # 8. 更新文件状态为 indexed
            file_asset.parse_status = "indexed"
            file_asset.error_message = None
            
            await db.commit()
            indexed_count += 1
            
        except Exception as e:
            # 捕获所有异常，标记为失败
            file_asset.parse_status = "failed"
            file_asset.error_message = str(e)
            await db.commit()
            failed_count += 1
            failed_files.append(FailedFileInfo(
                file_id=file_asset.id,
                file_name=file_asset.file_name,
                error=str(e)
            ))
    
    # 返回结果
    return ProjectIndexResponse(
        message="项目知识库索引完成",
        indexed_count=indexed_count,
        failed_count=failed_count,
        failed_files=failed_files
    )
