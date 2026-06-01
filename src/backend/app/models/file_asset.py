# ========================================
# Project Insight Copilot v0.2
# FileAsset 数据模型
# ========================================
# 定义文件资产的数据模型，用于管理上传的项目文件
# ========================================

import uuid
from datetime import datetime
from typing import Optional, Dict, Any

from sqlalchemy import String, Text, DateTime, Integer, func, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class FileAsset(Base):
    """
    文件资产数据模型
    用于管理用户上传的项目文件，每个文件属于一个项目
    
    字段说明：
    - id: 文件唯一标识符（UUID）
    - project_id: 所属项目 ID
    - file_name: 原始文件名
    - file_type: 文件类型（从扩展名推断：md, txt, pdf, docx）
    - file_size: 文件大小（字节）
    - storage_path: 文件在服务器上的存储路径
    - parse_status: 解析状态（子阶段 A 固定为 'uploaded'）
    - error_message: 解析失败原因（预留字段）
    - chunk_count: 切片数量（预留字段，子阶段 A 为 0）
    - created_at: 上传时间
    """
    
    __tablename__ = "file_assets"
    
    # 主键：使用 UUID 作为文件标识符
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        comment="文件唯一标识符"
    )
    
    # 所属项目 ID
    project_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属项目 ID"
    )
    
    # 原始文件名
    file_name: Mapped[str] = mapped_column(
        String(512),
        nullable=False,
        comment="原始文件名"
    )
    
    # 文件类型
    # 从扩展名推断，支持：md, txt, pdf, docx
    file_type: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        comment="文件类型：md, txt, pdf, docx"
    )
    
    # 文件大小（字节）
    file_size: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="文件大小（字节）"
    )
    
    # 文件存储路径
    # 格式：data/uploads/{project_id}/{file_name}
    storage_path: Mapped[str] = mapped_column(
        String(1024),
        nullable=False,
        comment="文件在服务器上的存储路径"
    )
    
    # 解析状态
    # 子阶段 A：固定为 'uploaded'
    # 后续阶段可能的值：uploaded, parsing, parsed, failed
    parse_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="uploaded",
        comment="解析状态：uploaded（已上传）"
    )
    
    # 错误消息（预留字段）
    # 解析失败时存储错误信息
    error_message: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="解析失败原因（预留字段）"
    )
    
    # 切片数量（预留字段）
    # 子阶段 C 实现切片后使用
    chunk_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="切片数量（预留字段）"
    )
    
    # 创建时间
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        comment="上传时间"
    )
    
    # 关系：关联到 Project 模型
    # 用于通过文件查询所属项目
    # lazy="select" 表示在访问时才加载
    project: Mapped["Project"] = relationship(  # noqa: F821
        "Project",
        back_populates="files",
        lazy="select"
    )
    
    # 关系：关联到 DocumentChunk 模型
    # 用于通过文件查询其所有切片
    # cascade="all, delete-orphan" 表示删除文件时同时删除所有切片
    chunks: Mapped[list["DocumentChunk"]] = relationship(  # noqa: F821
        "DocumentChunk",
        back_populates="file_asset",
        lazy="select",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<FileAsset(id={self.id}, file_name={self.file_name}, project_id={self.project_id})>"
    
    def to_dict(self) -> Dict[str, Any]:
        """
        将模型转换为字典格式
        用于 API 响应
        """
        return {
            "id": self.id,
            "project_id": self.project_id,
            "file_name": self.file_name,
            "file_type": self.file_type,
            "file_size": self.file_size,
            "storage_path": self.storage_path,
            "parse_status": self.parse_status,
            "error_message": self.error_message,
            "chunk_count": self.chunk_count,
            "created_at": self.created_at.isoformat() if self.created_at else None,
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
        """
        status_map = {
            "uploaded": "已上传",
            "parsing": "解析中",
            "parsed": "已解析",
            "indexing": "索引中",
            "indexed": "已索引",
            "failed": "失败",
        }
        return status_map.get(self.parse_status, self.parse_status)
