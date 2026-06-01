# ========================================
# Project Insight Copilot v0.2
# Search API Pydantic 模型
# ========================================
# 定义检索接口的请求/响应数据模型
# ========================================

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


# ========================================
# 请求模型
# ========================================

class SearchRequest(BaseModel):
    """
    检索请求模型
    
    字段说明：
    - query: 用户的查询问题文本
    - top_k: 返回结果数量，默认 5，最大 8
    - min_similarity_threshold: 最低相似度阈值，默认 0.6
    """
    
    query: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="用户的查询问题文本"
    )
    
    top_k: int = Field(
        default=5,
        ge=1,
        le=8,
        description="返回结果数量，默认 5，最大 8（复杂问题可设置为 8）"
    )
    
    min_similarity_threshold: float = Field(
        default=0.6,
        ge=0.0,
        le=1.0,
        description="最低相似度阈值，默认 0.6（60%相似度）"
    )
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "query": "项目的整体架构是什么？",
                    "top_k": 5,
                    "min_similarity_threshold": 0.6
                }
            ]
        }
    }


# ========================================
# 响应模型
# ========================================

class SearchResultItem(BaseModel):
    """
    单个检索结果项
    
    包含所有要求的字段：
    - chunk_id: 切片唯一标识符
    - content: 切片完整内容
    - snippet: 内容预览（前200字符）
    - file_name: 文件名
    - file_path: 文件路径
    - section_title: 章节标题（Markdown解析时提取）
    - chunk_index: 切片在文件中的序号
    - page_number: 页码（PDF解析时提取）
    - start_line: 起始行号
    - end_line: 结束行号
    - similarity_score: 相似度分数（0.0-1.0）
    """
    
    chunk_id: str = Field(description="切片唯一标识符")
    content: str = Field(description="切片完整内容")
    snippet: Optional[str] = Field(default=None, description="内容预览（前200字符）")
    file_name: Optional[str] = Field(default=None, description="文件名")
    file_path: Optional[str] = Field(default=None, description="文件路径")
    section_title: Optional[str] = Field(default=None, description="章节标题（Markdown解析时提取）")
    chunk_index: Optional[int] = Field(default=None, description="切片在文件中的序号")
    page_number: Optional[str] = Field(default=None, description="页码（PDF解析时提取）")
    start_line: Optional[int] = Field(default=None, description="起始行号")
    end_line: Optional[int] = Field(default=None, description="结束行号")
    similarity_score: float = Field(description="相似度分数（0.0-1.0）")
    
    @classmethod
    def from_vector_result(
        cls,
        vector_id: str,
        content: str,
        score: float,
        metadata: Dict[str, Any] = None
    ) -> "SearchResultItem":
        """
        从向量检索结果创建 SearchResultItem
        
        参数：
        - vector_id: 向量库中的 ID
        - content: 文档内容
        - score: 相似度分数
        - metadata: 元数据字典（包含 file_name, file_path 等）
        
        返回：
        - SearchResultItem 实例
        """
        # 生成 snippet（前200字符）
        snippet = cls._generate_snippet(content)
        
        # 解析 metadata
        meta = metadata or {}
        
        # 解析 chunk_index（存储为字符串，需要转换）
        chunk_index = None
        chunk_index_str = meta.get("chunk_index")
        if chunk_index_str is not None and chunk_index_str != "":
            try:
                chunk_index = int(chunk_index_str)
            except (ValueError, TypeError):
                pass
        
        # 解析 start_line（存储为字符串，需要转换）
        start_line = None
        start_line_str = meta.get("start_line")
        if start_line_str is not None and start_line_str != "":
            try:
                start_line = int(start_line_str)
            except (ValueError, TypeError):
                pass
        
        # 解析 end_line（存储为字符串，需要转换）
        end_line = None
        end_line_str = meta.get("end_line")
        if end_line_str is not None and end_line_str != "":
            try:
                end_line = int(end_line_str)
            except (ValueError, TypeError):
                pass
        
        return cls(
            chunk_id=vector_id,
            content=content,
            snippet=snippet,
            file_name=meta.get("file_name") or None,
            file_path=meta.get("file_path") or None,
            section_title=meta.get("section_title") or None,
            chunk_index=chunk_index,
            page_number=meta.get("page_number") or None,
            start_line=start_line,
            end_line=end_line,
            similarity_score=score
        )
    
    @staticmethod
    def _generate_snippet(content: str, max_length: int = 200) -> str:
        """
        生成内容预览
        
        参数：
        - content: 完整内容
        - max_length: 最大长度，默认 200
        
        返回：
        - 截取后的内容，超出部分用 "..." 结尾
        """
        if not content:
            return ""
        
        # 去除多余的空白字符
        cleaned = " ".join(content.split())
        
        if len(cleaned) <= max_length:
            return cleaned
        
        return cleaned[:max_length] + "..."
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "chunk_id": "550e8400-e29b-41d4-a716-446655440001",
                    "content": "## 系统架构\n\n本项目采用前后端分离架构，前端使用 Next.js + React，后端使用 FastAPI + SQLite。",
                    "snippet": "## 系统架构 本项目采用前后端分离架构，前端使用 Next.js + React，后端使用 FastAPI + SQLite。",
                    "file_name": "项目架构.md",
                    "file_path": "./data/uploads/project-id/项目架构.md",
                    "section_title": "系统架构",
                    "chunk_index": 0,
                    "page_number": "",
                    "start_line": 1,
                    "end_line": 50,
                    "similarity_score": 0.85
                }
            ]
        }
    }


class SearchResponse(BaseModel):
    """
    检索响应模型
    
    字段说明：
    - query: 用户的原始查询
    - results: 检索结果列表
    - total: 有效结果数量
    - sufficient: 资料是否充足
    - message: 资料不足时的提示信息
    - reason: 资料不足的原因
    """
    
    query: str = Field(description="用户的原始查询")
    results: List[SearchResultItem] = Field(default_factory=list, description="检索结果列表")
    total: int = Field(default=0, description="有效结果数量")
    sufficient: bool = Field(default=True, description="资料是否充足")
    message: Optional[str] = Field(default=None, description="资料不足时的提示信息")
    reason: Optional[str] = Field(default=None, description="资料不足的原因：no_matching_chunks / below_similarity_threshold")
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                # 有结果时的示例
                {
                    "query": "项目的整体架构是什么？",
                    "results": [
                        {
                            "chunk_id": "550e8400-e29b-41d4-a716-446655440001",
                            "content": "## 系统架构\n\n本项目采用前后端分离架构...",
                            "snippet": "## 系统架构 本项目采用前后端分离架构...",
                            "file_name": "项目架构.md",
                            "file_path": "./data/uploads/project-id/项目架构.md",
                            "section_title": "系统架构",
                            "chunk_index": 0,
                            "page_number": "",
                            "start_line": 1,
                            "end_line": 50,
                            "similarity_score": 0.85
                        }
                    ],
                    "total": 1,
                    "sufficient": True,
                    "message": None,
                    "reason": None
                },
                # 资料不足时的示例
                {
                    "query": "数据库表结构是什么？",
                    "results": [],
                    "total": 0,
                    "sufficient": False,
                    "message": "当前资料不足以回答该问题，请补充相关文档。",
                    "reason": "no_matching_chunks"
                }
            ]
        }
    }


# ========================================
# Chunk 列表响应模型
# ========================================

class ChunkListItem(BaseModel):
    """
    切片列表项
    
    用于 GET /api/projects/{project_id}/chunks 接口
    """
    
    id: str = Field(description="切片唯一标识符")
    chunk_id: str = Field(description="切片唯一标识符（与 id 一致，便于统一使用）")
    file_id: Optional[str] = Field(default=None, description="所属文件 ID")
    file_name: Optional[str] = Field(default=None, description="文件名")
    file_path: Optional[str] = Field(default=None, description="文件路径")
    section_title: Optional[str] = Field(default=None, description="章节标题")
    chunk_index: Optional[int] = Field(default=None, description="切片序号")
    start_line: Optional[int] = Field(default=None, description="起始行号")
    end_line: Optional[int] = Field(default=None, description="结束行号")
    content: str = Field(description="切片内容")
    
    @classmethod
    def from_document_chunk(cls, chunk: Any) -> "ChunkListItem":
        """
        从 DocumentChunk 模型创建 ChunkListItem
        
        参数：
        - chunk: DocumentChunk 实例
        
        返回：
        - ChunkListItem 实例
        """
        return cls(
            id=chunk.id,
            chunk_id=chunk.id,
            file_id=chunk.file_id,
            file_name=chunk.file_name,
            file_path=chunk.file_path,
            section_title=chunk.section_title,
            chunk_index=chunk.chunk_index,
            start_line=chunk.start_line,
            end_line=chunk.end_line,
            content=chunk.content
        )


class ChunkListResponse(BaseModel):
    """
    切片列表响应模型
    
    用于 GET /api/projects/{project_id}/chunks 接口
    """
    
    chunks: List[ChunkListItem] = Field(default_factory=list, description="切片列表")
    total: int = Field(default=0, description="总数")
    skip: int = Field(default=0, description="分页跳过数量")
    limit: int = Field(default=50, description="分页限制数量")
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "chunks": [
                        {
                            "id": "550e8400-e29b-41d4-a716-446655440001",
                            "chunk_id": "550e8400-e29b-41d4-a716-446655440001",
                            "file_id": "550e8400-e29b-41d4-a716-446655440000",
                            "file_name": "项目架构.md",
                            "file_path": "./data/uploads/project-id/项目架构.md",
                            "section_title": "系统架构",
                            "chunk_index": 0,
                            "start_line": 1,
                            "end_line": 50,
                            "content": "## 系统架构\n\n本项目采用前后端分离架构..."
                        }
                    ],
                    "total": 1,
                    "skip": 0,
                    "limit": 50
                }
            ]
        }
    }
