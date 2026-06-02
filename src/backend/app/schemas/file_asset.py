# ========================================
# Project Insight Copilot v0.2
# FileAsset Pydantic 模型
# ========================================
# 定义文件管理的 API 响应数据模型
# 子阶段 A：只实现响应模型，不实现解析/切片相关请求模型
# ========================================

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


# ========================================
# 响应模型
# ========================================

class FileAssetResponse(BaseModel):
    """
    文件详情的响应模型
    用于 API 返回文件信息
    
    字段说明：
    - id: 文件唯一标识符
    - project_id: 所属项目 ID
    - file_name: 原始文件名
    - file_type: 文件类型（md, txt, pdf, docx）
    - file_size: 文件大小（字节）
    - storage_path: 存储路径（不对外暴露，子阶段 A 暂不返回）
    - parse_status: 解析状态（子阶段 A 固定为 'uploaded'）
    - error_message: 错误消息（预留字段）
    - chunk_count: 切片数量（预留字段，子阶段 A 为 0）
    - created_at: 上传时间
    """
    
    id: str = Field(description="文件唯一标识符")
    project_id: str = Field(description="所属项目 ID")
    file_name: str = Field(description="原始文件名")
    file_type: Optional[str] = Field(default=None, description="文件类型：md, txt, pdf, docx")
    file_size: int = Field(description="文件大小（字节）")
    parse_status: str = Field(description="解析状态：uploaded（已上传）")
    error_message: Optional[str] = Field(default=None, description="解析失败原因（预留字段）")
    chunk_count: int = Field(default=0, description="切片数量（预留字段）")
    created_at: datetime = Field(description="上传时间")
    
    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "examples": [
                {
                    "id": "550e8400-e29b-41d4-a716-446655440001",
                    "project_id": "550e8400-e29b-41d4-a716-446655440000",
                    "file_name": "项目需求文档.md",
                    "file_type": "md",
                    "file_size": 10240,
                    "parse_status": "uploaded",
                    "error_message": None,
                    "chunk_count": 0,
                    "created_at": "2026-04-30T12:00:00"
                }
            ]
        }
    }
    
    def get_formatted_file_size(self) -> str:
        """
        获取格式化的文件大小
        将字节转换为人类可读的格式（B, KB, MB, GB）
        """
        size = self.file_size
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"
    
    def get_file_type_display(self) -> str:
        """
        获取文件类型的显示文本
        """
        type_map = {
            "md": "Markdown",
            "txt": "纯文本",
            "pdf": "PDF",
            "docx": "Word 文档",
        }
        return type_map.get(self.file_type or "", self.file_type or "未知")
    
    def get_parse_status_display(self) -> str:
        """
        获取解析状态的显示文本
        子阶段 A 只有 'uploaded' 状态
        """
        status_map = {
            "uploaded": "已上传",
            "parsing": "解析中",
            "parsed": "已解析",
            "failed": "解析失败",
        }
        return status_map.get(self.parse_status, self.parse_status)


class FileAssetListResponse(BaseModel):
    """
    文件列表的响应模型
    用于返回项目下的所有文件列表
    """
    
    files: List[FileAssetResponse] = Field(description="文件列表")
    total: int = Field(description="文件总数")
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "files": [
                        {
                            "id": "550e8400-e29b-41d4-a716-446655440001",
                            "project_id": "550e8400-e29b-41d4-a716-446655440000",
                            "file_name": "项目需求文档.md",
                            "file_type": "md",
                            "file_size": 10240,
                            "parse_status": "uploaded",
                            "error_message": None,
                            "chunk_count": 0,
                            "created_at": "2026-04-30T12:00:00"
                        }
                    ],
                    "total": 1
                }
            ]
        }
    }


# ========================================
# 上传响应模型
# ========================================

class UploadPolicyResponse(BaseModel):
    """Runtime upload contract exposed to API consumers."""

    allowed_extensions: List[str] = Field(description="允许上传的文件扩展名")
    max_file_size_mb: int = Field(description="单个文件最大大小（MB）")


class FileUploadResponse(BaseModel):
    """
    文件上传的响应模型
    用于返回上传结果
    """
    
    id: str = Field(description="文件唯一标识符")
    project_id: str = Field(description="所属项目 ID")
    file_name: str = Field(description="原始文件名")
    file_type: Optional[str] = Field(default=None, description="文件类型")
    file_size: int = Field(description="文件大小（字节）")
    parse_status: str = Field(default="uploaded", description="解析状态")
    created_at: datetime = Field(description="上传时间")
    
    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "examples": [
                {
                    "id": "550e8400-e29b-41d4-a716-446655440001",
                    "project_id": "550e8400-e29b-41d4-a716-446655440000",
                    "file_name": "项目需求文档.md",
                    "file_type": "md",
                    "file_size": 10240,
                    "parse_status": "uploaded",
                    "created_at": "2026-04-30T12:00:00"
                }
            ]
        }
    }


# ========================================
# 删除响应模型
# ========================================

class FileDeleteResponse(BaseModel):
    """
    文件删除的响应模型
    用于返回删除结果
    """
    
    success: bool = Field(description="是否删除成功")
    message: str = Field(description="删除结果消息")
    file_id: str = Field(description="被删除的文件 ID")
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "success": True,
                    "message": "文件删除成功",
                    "file_id": "550e8400-e29b-41d4-a716-446655440001"
                }
            ]
        }
    }


# ========================================
# 索引响应模型
# ========================================

class FailedFileInfo(BaseModel):
    """
    索引失败的文件信息
    """
    
    file_id: str = Field(description="文件 ID")
    file_name: str = Field(description="文件名")
    error: str = Field(description="失败原因")
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "file_id": "550e8400-e29b-41d4-a716-446655440002",
                    "file_name": "损坏的文件.pdf",
                    "error": "Embedding 生成失败: API 连接超时"
                }
            ]
        }
    }


class ProjectIndexResponse(BaseModel):
    """
    项目知识库索引的响应模型
    用于返回 POST /api/projects/{project_id}/index 的结果
    """
    
    message: str = Field(description="结果消息")
    indexed_count: int = Field(description="成功索引的文件数量")
    failed_count: int = Field(description="索引失败的文件数量")
    failed_files: List[FailedFileInfo] = Field(
        default_factory=list, 
        description="索引失败的文件详情列表"
    )
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "message": "批量索引完成",
                    "indexed_count": 3,
                    "failed_count": 1,
                    "failed_files": [
                        {
                            "file_id": "550e8400-e29b-41d4-a716-446655440002",
                            "file_name": "损坏的文件.pdf",
                            "error": "Embedding 生成失败: API 连接超时"
                        }
                    ]
                }
            ]
        }
    }
