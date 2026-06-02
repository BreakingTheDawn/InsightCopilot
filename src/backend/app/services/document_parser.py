# ========================================
# Project Insight Copilot v0.2
# 文档解析服务
# ========================================
# 支持的文件类型：文档与文本源码
# 统一输出：纯文本内容 + 元数据
# ========================================

import os
import re
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass

from app.file_contract import (
    DOCX_EXTENSIONS,
    MARKDOWN_EXTENSIONS,
    PDF_EXTENSIONS,
    TEXT_SOURCE_EXTENSIONS,
)

# 尝试导入可选依赖
try:
    import pypdf
    HAS_PYPDF = True
except ImportError:
    HAS_PYPDF = False

try:
    from docx import Document
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

try:
    from bs4 import BeautifulSoup
    HAS_BS4 = True
except ImportError:
    HAS_BS4 = False

try:
    import markdown
    HAS_MARKDOWN = True
except ImportError:
    HAS_MARKDOWN = False


@dataclass
class ParseResult:
    """
    解析结果数据结构
    """
    success: bool                    # 是否解析成功
    content: str = ""                # 提取的纯文本内容
    error_message: str = ""          # 错误信息（如果失败）
    metadata: Dict[str, Any] = None  # 元数据
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class BaseParser(ABC):
    """
    解析器基类
    """
    
    @abstractmethod
    def parse(self, file_path: str) -> ParseResult:
        """
        解析文件，返回 ParseResult
        """
        pass
    
    @property
    @abstractmethod
    def supported_extensions(self) -> List[str]:
        """
        返回支持的文件扩展名列表
        """
        pass
    
    def _read_file(self, file_path: str, encoding: str = "utf-8") -> str:
        """
        安全读取文本文件
        """
        try:
            # 先尝试 utf-8
            with open(file_path, "r", encoding=encoding) as f:
                return f.read()
        except UnicodeDecodeError:
            # 尝试 gbk
            try:
                with open(file_path, "r", encoding="gbk") as f:
                    return f.read()
            except UnicodeDecodeError:
                # 最后尝试 latin-1（不报错）
                with open(file_path, "r", encoding="latin-1") as f:
                    return f.read()


class TxtParser(BaseParser):
    """
    纯文本和文本源码解析器
    """
    
    @property
    def supported_extensions(self) -> List[str]:
        return list(TEXT_SOURCE_EXTENSIONS)
    
    def parse(self, file_path: str) -> ParseResult:
        try:
            content = self._read_file(file_path)
            
            # 简单的清洗：去除过多空行
            # 将连续 3 个以上换行符替换为 2 个
            content = re.sub(r'\n{3,}', '\n\n', content)
            
            file_type = os.path.splitext(file_path)[1].lower().lstrip(".") or "txt"

            return ParseResult(
                success=True,
                content=content,
                metadata={
                    "file_type": file_type,
                    "encoding_detected": "utf-8/gbk",
                }
            )
        except Exception as e:
            return ParseResult(
                success=False,
                error_message=f"TXT 解析失败: {str(e)}"
            )


class MarkdownParser(BaseParser):
    """
    Markdown 文件解析器
    额外功能：提取标题层级结构
    """
    
    @property
    def supported_extensions(self) -> List[str]:
        return list(MARKDOWN_EXTENSIONS)
    
    def parse(self, file_path: str) -> ParseResult:
        try:
            raw_content = self._read_file(file_path)
            
            # 提取标题结构（用于后续切片）
            titles = self._extract_titles(raw_content)
            
            # 清洗 Markdown 标记，但保留基本结构
            # 这里我们保留原始 Markdown，因为切片时需要按标题切分
            # 向量化时可以用原始 Markdown 或转为纯文本
            
            return ParseResult(
                success=True,
                content=raw_content,  # 保留原始 Markdown
                metadata={
                    "file_type": "markdown",
                    "titles": titles,
                    "has_markdown": True,
                }
            )
        except Exception as e:
            return ParseResult(
                success=False,
                error_message=f"Markdown 解析失败: {str(e)}"
            )
    
    def _extract_titles(self, content: str) -> List[Dict[str, Any]]:
        """
        提取 Markdown 中的标题结构
        返回格式：[{"level": 1, "text": "标题", "line": 10}, ...]
        """
        titles = []
        lines = content.split('\n')
        
        for i, line in enumerate(lines):
            # 匹配 # 开头的标题
            match = re.match(r'^(#{1,6})\s+(.+)$', line.strip())
            if match:
                level = len(match.group(1))
                text = match.group(2).strip()
                titles.append({
                    "level": level,
                    "text": text,
                    "line": i + 1,  # 行号从 1 开始
                })
        
        return titles
    
    def to_plain_text(self, markdown_content: str) -> str:
        """
        可选：将 Markdown 转为纯文本（用于向量化）
        """
        if not HAS_MARKDOWN or not HAS_BS4:
            # 如果没有依赖，简单去除一些标记
            text = re.sub(r'#{1,6}\s+', '', markdown_content)  # 去除 #
            text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)    # 去除 **
            text = re.sub(r'\*([^*]+)\*', r'\1', text)        # 去除 *
            text = re.sub(r'`[^`]+`', '', text)                # 去除行内代码
            return text
        
        # 使用 markdown + beautifulsoup 转为纯文本
        html = markdown.markdown(markdown_content)
        soup = BeautifulSoup(html, 'html.parser')
        return soup.get_text(separator='\n')


class PdfParser(BaseParser):
    """
    PDF 文件解析器
    依赖：pypdf
    """
    
    @property
    def supported_extensions(self) -> List[str]:
        return list(PDF_EXTENSIONS)
    
    def parse(self, file_path: str) -> ParseResult:
        if not HAS_PYPDF:
            return ParseResult(
                success=False,
                error_message="PDF 解析需要安装 pypdf: pip install pypdf"
            )
        
        try:
            content_parts = []
            metadata = {
                "file_type": "pdf",
                "page_count": 0,
            }
            
            with open(file_path, "rb") as f:
                reader = pypdf.PdfReader(f)
                metadata["page_count"] = len(reader.pages)
                
                # 提取每一页的文本
                for i, page in enumerate(reader.pages):
                    page_text = page.extract_text()
                    if page_text:
                        # 记录页码（用于后续切片）
                        content_parts.append(f"--- 第 {i+1} 页 ---\n{page_text}")
            
            content = "\n\n".join(content_parts)
            
            return ParseResult(
                success=True,
                content=content,
                metadata=metadata
            )
        except Exception as e:
            return ParseResult(
                success=False,
                error_message=f"PDF 解析失败: {str(e)}"
            )


class DocxParser(BaseParser):
    """
    Word 文档解析器
    依赖：python-docx
    """
    
    @property
    def supported_extensions(self) -> List[str]:
        return list(DOCX_EXTENSIONS)
    
    def parse(self, file_path: str) -> ParseResult:
        if not HAS_DOCX:
            return ParseResult(
                success=False,
                error_message="DOCX 解析需要安装 python-docx: pip install python-docx"
            )
        
        try:
            content_parts = []
            doc = Document(file_path)
            
            # 提取段落
            for para in doc.paragraphs:
                if para.text.strip():
                    content_parts.append(para.text)
            
            # 提取表格（简单转为文本）
            for table in doc.tables:
                content_parts.append("\n--- 表格 ---\n")
                for row in table.rows:
                    row_text = " | ".join(cell.text for cell in row.cells)
                    content_parts.append(row_text)
            
            content = "\n\n".join(content_parts)
            
            return ParseResult(
                success=True,
                content=content,
                metadata={
                    "file_type": "docx",
                    "paragraph_count": len(doc.paragraphs),
                    "table_count": len(doc.tables),
                }
            )
        except Exception as e:
            return ParseResult(
                success=False,
                error_message=f"DOCX 解析失败: {str(e)}"
            )


class DocumentParserService:
    """
    文档解析服务统一入口
    根据文件扩展名选择合适的解析器
    """
    
    def __init__(self):
        self._parsers: List[BaseParser] = [
            TxtParser(),
            MarkdownParser(),
            PdfParser(),
            DocxParser(),
        ]
        
        # 构建扩展名到解析器的映射
        self._ext_map: Dict[str, BaseParser] = {}
        for parser in self._parsers:
            for ext in parser.supported_extensions:
                self._ext_map[ext.lower()] = parser
    
    def get_supported_extensions(self) -> List[str]:
        """
        获取所有支持的文件扩展名
        """
        return list(self._ext_map.keys())
    
    def parse(self, file_path: str, file_type_hint: str = None) -> ParseResult:
        """
        解析文件
        
        参数：
        - file_path: 文件路径
        - file_type_hint: 文件类型提示（如 'md', 'pdf'），可选
        
        返回：
        - ParseResult 对象
        """
        # 确定文件扩展名
        if file_type_hint:
            ext = f".{file_type_hint.lower()}"
        else:
            ext = os.path.splitext(file_path)[1].lower()
        
        # 查找解析器
        parser = self._ext_map.get(ext)
        
        if not parser:
            return ParseResult(
                success=False,
                error_message=f"不支持的文件类型: {ext}"
            )
        
        # 执行解析
        return parser.parse(file_path)
    
    def parse_from_bytes(self, content: bytes, file_type: str) -> ParseResult:
        """
        从字节内容解析（备选方法，当前不使用）
        当前实现：先写入临时文件再解析
        """
        import tempfile
        
        ext = f".{file_type.lower()}"
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as f:
            f.write(content)
            temp_path = f.name
        
        try:
            result = self.parse(temp_path, file_type)
            return result
        finally:
            # 清理临时文件
            if os.path.exists(temp_path):
                os.unlink(temp_path)


# 便捷函数：创建解析器服务实例
def create_parser() -> DocumentParserService:
    return DocumentParserService()
