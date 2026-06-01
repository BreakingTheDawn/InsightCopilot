# ========================================
# Project Insight Copilot v0.2
# 文档切片服务
# ========================================
# 切片策略：
# - Markdown：按标题层级 + 字符长度
# - 普通文档：按段落 + 字符长度
# ========================================

import re
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass


@dataclass
class Chunk:
    """
    单个切片的数据结构
    """
    content: str                    # 切片内容
    index: int                      # 切片序号
    section_title: str = ""         # 所属标题（Markdown）
    start_line: Optional[int] = None  # 起始行号
    end_line: Optional[int] = None    # 结束行号
    metadata: Dict[str, Any] = None   # 额外元数据
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class ChunkerConfig:
    """
    切片配置
    """
    
    # Markdown 文档配置
    MARKDOWN_CHUNK_SIZE = 800        # 目标字符数
    MARKDOWN_OVERLAP = 100            # 重叠字符数
    MARKDOWN_SPLIT_BY_TITLE = True    # 是否优先按标题切分
    
    # 普通文档配置
    GENERAL_CHUNK_SIZE = 600
    GENERAL_OVERLAP = 80
    
    # 代码文件配置（预留）
    CODE_CHUNK_LINES = 300
    CODE_OVERLAP_LINES = 30


class BaseChunker(ABC):
    """
    切片器基类
    """
    
    @abstractmethod
    def chunk(self, content: str, metadata: Dict[str, Any] = None) -> List[Chunk]:
        """
        将内容切分为多个 Chunk
        """
        pass


class MarkdownChunker(BaseChunker):
    """
    Markdown 文档切片器
    策略：优先按标题层级切分，再按字符长度切分
    """
    
    def __init__(
        self,
        chunk_size: int = ChunkerConfig.MARKDOWN_CHUNK_SIZE,
        overlap: int = ChunkerConfig.MARKDOWN_OVERLAP,
        split_by_title: bool = ChunkerConfig.MARKDOWN_SPLIT_BY_TITLE
    ):
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.split_by_title = split_by_title
    
    def chunk(self, content: str, metadata: Dict[str, Any] = None) -> List[Chunk]:
        if not content.strip():
            return []
        
        chunks: List[Chunk] = []
        lines = content.split('\n')
        
        # 提取标题位置
        title_positions = self._find_title_positions(lines)
        
        if self.split_by_title and title_positions:
            # 按标题切分
            chunks = self._chunk_by_titles(lines, title_positions)
        else:
            # 简单按字符切分
            chunks = self._chunk_by_chars(content)
        
        # 添加序号
        for i, chunk in enumerate(chunks):
            chunk.index = i
        
        return chunks
    
    def _find_title_positions(self, lines: List[str]) -> List[Tuple[int, int, str]]:
        """
        找出所有标题的位置
        返回：[(行号, 层级, 标题文本), ...]
        """
        positions = []
        for i, line in enumerate(lines):
            match = re.match(r'^(#{1,6})\s+(.+)$', line.strip())
            if match:
                level = len(match.group(1))
                text = match.group(2).strip()
                positions.append((i, level, text))
        return positions
    
    def _chunk_by_titles(
        self,
        lines: List[str],
        title_positions: List[Tuple[int, int, str]]
    ) -> List[Chunk]:
        """
        按标题层级切分
        """
        chunks: List[Chunk] = []
        
        # 如果没有标题，回退到按字符切分
        if not title_positions:
            return self._chunk_by_chars('\n'.join(lines))
        
        # 添加虚拟的"文档开始"位置
        title_positions = [(-1, 0, "文档开始")] + title_positions
        
        # 遍历每个标题区块
        for i in range(len(title_positions)):
            start_line, level, title = title_positions[i]
            
            # 确定结束行
            if i + 1 < len(title_positions):
                end_line = title_positions[i + 1][0] - 1
            else:
                end_line = len(lines) - 1
            
            # 提取区块内容
            if start_line < 0:
                # 第一个区块（文档开始到第一个标题之前）
                block_lines = lines[:end_line + 1]
            else:
                block_lines = lines[start_line:end_line + 1]
            
            block_content = '\n'.join(block_lines)
            
            # 如果区块太大，进一步按字符切分
            if len(block_content) > self.chunk_size * 1.5:
                sub_chunks = self._chunk_by_chars(block_content)
                for j, sub_chunk in enumerate(sub_chunks):
                    sub_chunk.section_title = title
                    # 计算行号偏移
                    sub_chunk.start_line = start_line + 1 if start_line >= 0 else 1
                    sub_chunk.end_line = end_line + 1
                    chunks.append(sub_chunk)
            else:
                chunk = Chunk(
                    content=block_content,
                    index=len(chunks),
                    section_title=title,
                    start_line=start_line + 1 if start_line >= 0 else 1,
                    end_line=end_line + 1,
                )
                chunks.append(chunk)
        
        return chunks
    
    def _chunk_by_chars(self, content: str) -> List[Chunk]:
        """
        按字符数切分
        """
        chunks: List[Chunk] = []
        
        if not content:
            return chunks
        
        # 按段落分割，保持语义
        paragraphs = re.split(r'\n{2,}', content)
        
        current_chunk = ""
        current_length = 0
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            
            para_length = len(para)
            
            # 如果当前段落本身就超过 chunk_size，需要切分段落
            if para_length > self.chunk_size:
                # 先保存当前 chunk
                if current_chunk:
                    chunks.append(Chunk(
                        content=current_chunk.strip(),
                        index=len(chunks)
                    ))
                    current_chunk = ""
                    current_length = 0
                
                # 切分长段落
                for i in range(0, para_length, self.chunk_size - self.overlap):
                    chunk_content = para[i:i + self.chunk_size]
                    chunks.append(Chunk(
                        content=chunk_content,
                        index=len(chunks)
                    ))
            
            # 否则，检查是否需要新 chunk
            elif current_length + para_length > self.chunk_size and current_length > 0:
                # 保存当前 chunk
                chunks.append(Chunk(
                    content=current_chunk.strip(),
                    index=len(chunks)
                ))
                
                # 开始新 chunk，带重叠
                if self.overlap > 0 and current_length > self.overlap:
                    # 从当前 chunk 末尾取 overlap 长度作为新 chunk 开头
                    overlap_text = current_chunk[-self.overlap:]
                    current_chunk = overlap_text + "\n\n" + para
                    current_length = len(current_chunk)
                else:
                    current_chunk = para
                    current_length = para_length
            else:
                # 添加到当前 chunk
                if current_chunk:
                    current_chunk += "\n\n"
                    current_length += 2  # 换行符
                current_chunk += para
                current_length += para_length
        
        # 保存最后一个 chunk
        if current_chunk.strip():
            chunks.append(Chunk(
                content=current_chunk.strip(),
                index=len(chunks)
            ))
        
        return chunks


class GeneralTextChunker(BaseChunker):
    """
    普通文本切片器（用于 txt/pdf/docx）
    策略：按段落 + 字符长度
    """
    
    def __init__(
        self,
        chunk_size: int = ChunkerConfig.GENERAL_CHUNK_SIZE,
        overlap: int = ChunkerConfig.GENERAL_OVERLAP
    ):
        self.chunk_size = chunk_size
        self.overlap = overlap
    
    def chunk(self, content: str, metadata: Dict[str, Any] = None) -> List[Chunk]:
        """
        简单实现：复用 MarkdownChunker 的字符切分逻辑
        """
        # 使用 MarkdownChunker 但不按标题切分
        chunker = MarkdownChunker(
            chunk_size=self.chunk_size,
            overlap=self.overlap,
            split_by_title=False
        )
        chunks = chunker.chunk(content, metadata)
        
        # 重新分配序号
        for i, chunk in enumerate(chunks):
            chunk.index = i
        
        return chunks


class ChunkerService:
    """
    切片服务统一入口
    """
    
    def __init__(self):
        self._markdown_chunker = MarkdownChunker()
        self._general_chunker = GeneralTextChunker()
    
    def chunk(
        self,
        content: str,
        file_type: str,
        metadata: Dict[str, Any] = None
    ) -> List[Chunk]:
        """
        根据文件类型选择切片器
        
        参数：
        - content: 文本内容
        - file_type: 文件类型（md/txt/pdf/docx）
        - metadata: 元数据（从解析器传入）
        
        返回：
        - Chunk 列表
        """
        if file_type in ["md", "markdown"]:
            return self._markdown_chunker.chunk(content, metadata)
        else:
            # txt/pdf/docx 使用普通切片器
            return self._general_chunker.chunk(content, metadata)
    
    def chunk_with_overlap(
        self,
        content: str,
        chunk_size: int,
        overlap: int
    ) -> List[Chunk]:
        """
        自定义参数的切片（高级用法）
        """
        chunker = GeneralTextChunker(chunk_size=chunk_size, overlap=overlap)
        return chunker.chunk(content)


# 便捷函数
def create_chunker() -> ChunkerService:
    return ChunkerService()
