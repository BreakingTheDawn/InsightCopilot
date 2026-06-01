# ========================================
# Project Insight Copilot v0.2
# DocumentChunk 数据模型
# ========================================
# 存储文档切片的元数据
# 向量内容存储在 Chroma 中，此处仅存元数据和关联
# ========================================

import uuid
from datetime import datetime
from typing import Optional, Dict, Any

from sqlalchemy import String, Text, DateTime, Integer, func, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class DocumentChunk(Base):
    """
    文档切片数据模型
    用于存储每个文档切片的元数据
    
    字段说明：
    - id: 切片唯一标识符（UUID）
    - project_id: 所属项目 ID
    - file_id: 所属文件 ID
    - chunk_index: 切片在文件中的序号（从 0 开始）
    - content: 切片的文本内容（保留副本，用于展示和二次处理）
    - section_title: 切片所在的标题（Markdown 解析时提取）
    - file_path: 文件在项目中的相对路径
    - file_name: 文件名
    - language: 代码语言（代码文件使用，可为空）
    - start_line: 起始行号（代码或文档行，可为空）
    - end_line: 结束行号，可为空
    - vector_id: 向量库中的 ID（关联 Chroma）
    - created_at: 创建时间
    """
    
    __tablename__ = "document_chunks"
    
    # 主键
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        comment="切片唯一标识符"
    )
    
    # 关联项目
    project_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属项目 ID"
    )
    
    # 关联文件
    file_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("file_assets.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属文件 ID"
    )
    
    # 切片序号
    chunk_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="切片在文件中的序号"
    )
    
    # 切片内容（保留副本）
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="切片的文本内容"
    )
    
    # 标题信息（Markdown 解析时提取）
    section_title: Mapped[Optional[str]] = mapped_column(
        String(512),
        nullable=True,
        comment="切片所在的标题"
    )
    
    # 文件路径信息
    file_path: Mapped[Optional[str]] = mapped_column(
        String(1024),
        nullable=True,
        comment="文件在项目中的相对路径"
    )
    
    file_name: Mapped[Optional[str]] = mapped_column(
        String(512),
        nullable=True,
        comment="文件名"
    )
    
    # 代码相关字段（预留）
    language: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="代码语言"
    )
    
    start_line: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="起始行号"
    )
    
    end_line: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="结束行号"
    )
    
    # 向量库关联
    vector_id: Mapped[Optional[str]] = mapped_column(
        String(64),
        nullable=True,
        comment="向量库中的 ID"
    )
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        comment="创建时间"
    )
    
    # 关系
    # 关联到 FileAsset
    file_asset: Mapped["FileAsset"] = relationship(  # noqa: F821
        "FileAsset",
        back_populates="chunks"
    )
    
    def __repr__(self) -> str:
        return f"<DocumentChunk(id={self.id}, file_id={self.file_id}, index={self.chunk_index})>"
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典格式，用于 API 响应
        """
        return {
            "id": self.id,
            "project_id": self.project_id,
            "file_id": self.file_id,
            "chunk_index": self.chunk_index,
            "content": self.content,
            "section_title": self.section_title,
            "file_path": self.file_path,
            "file_name": self.file_name,
            "language": self.language,
            "start_line": self.start_line,
            "end_line": self.end_line,
            "vector_id": self.vector_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
    
    def get_preview(self, max_length: int = 200) -> str:
        """
        获取内容预览（用于检索结果展示）
        """
        if len(self.content) <= max_length:
            return self.content
        return self.content[:max_length] + "..."
