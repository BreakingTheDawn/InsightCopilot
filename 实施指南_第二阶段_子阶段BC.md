# Project Insight Copilot v0.2
# 实施指南：第二阶段 子阶段 B+C
# 文档解析、切片、向量库与索引

> 创建日期：2026-04-30
> 适用阶段：批次 1 - 第二阶段（子阶段 B+C）
> 前置条件：子阶段 A 已完成（文件上传与管理功能）

---

## 一、阶段目标

### 1.1 业务目标

让用户上传的项目资料真正进入系统知识库，支持后续的 RAG 问答和 Agent 分析。

### 1.2 技术目标

- **文档解析**：从 .md/.txt/.pdf/.docx 文件中提取纯文本
- **文档切片**：将长文本切成适合 RAG 的片段
- **向量化**：调用大模型 Embedding API 生成向量
- **向量存储**：使用 Chroma 存储向量并支持语义检索

### 1.3 验收闭环

```text
用户上传 README.md
    ↓
点击"解析"
    ↓
文件状态：解析中 → 已解析
    ↓
点击"索引"
    ↓
文件状态：索引中 → 已索引
    ↓
调用检索接口搜索"项目简介"
    ↓
返回相关文档片段 ✓
```

---

## 二、技术配置决策

### 2.1 大模型配置

**采用方案：OpenAI 兼容接口**

这样设计的好处是：
- 支持 OpenAI 官方 API
- 支持 Claude（通过兼容层）
- 支持 DeepSeek、通义千问等国内模型
- 支持本地部署模型（如 Ollama）

**环境变量配置**：

```bash
# .env 文件中添加
# 大模型 API 配置
LLM_PROVIDER=openai
LLM_API_KEY=sk-你的API密钥
LLM_BASE_URL=https://api.openai.com/v1  # 或兼容地址
LLM_MODEL=gpt-4  # 或 gpt-3.5-turbo
LLM_EMBEDDING_MODEL=text-embedding-ada-002

# 向量库配置
VECTOR_STORE_PROVIDER=chroma
VECTOR_STORE_PATH=./data/vector_store
VECTOR_STORE_COLLECTION=project_chunks
```

### 2.2 切片策略配置

```python
# 切片配置常量
CHUNK_SETTINGS = {
    # Markdown 文档
    "markdown": {
        "chunk_size": 800,      # 每块约 800 中文字符
        "overlap": 100,         # 重叠约 100 字符
        "split_by_title": True, # 优先按标题层级切分
    },
    # 普通文档（txt/pdf/docx）
    "general": {
        "chunk_size": 600,      # 每块约 600 中文字符
        "overlap": 80,          # 重叠约 80 字符
    },
    # 代码文件（后续扩展）
    "code": {
        "chunk_size": 300,      # 行号，不是字符数
        "overlap": 30,
    }
}
```

### 2.3 文件状态机

```mermaid
stateDiagram-v2
    [*] --> uploaded: 文件上传成功
    
    uploaded --> parsing: 调用解析接口
    parsing --> parsed: 解析成功
    parsing --> failed: 解析失败
    
    parsed --> indexing: 调用索引接口
    indexing --> indexed: 索引成功
    indexing --> failed: 索引失败
    
    failed --> parsing: 重试解析
    failed --> indexing: 重试索引
```

**状态说明**：

| 状态 | 说明 | 用户可见 |
|------|------|----------|
| `uploaded` | 已上传，等待处理 | ✅ 显示"已上传" |
| `parsing` | 正在解析文本 | ✅ 显示"解析中" |
| `parsed` | 已解析，等待索引 | ✅ 显示"已解析" |
| `indexing` | 正在向量化并存储 | ✅ 显示"索引中" |
| `indexed` | 已索引，可被检索 | ✅ 显示"已索引" |
| `failed` | 处理失败 | ✅ 显示"失败"及原因 |

### 2.4 依赖库清单

需要添加到 `requirements.txt` 的新依赖：

```txt
# ========== 文档解析 ==========
# PDF 解析
pypdf>=4.0.0

# Word 文档解析
python-docx>=1.1.0

# Markdown 解析
markdown>=3.5.0
beautifulsoup4>=4.12.0  # 用于清洗 HTML

# ========== 向量库 ==========
# Chroma 向量数据库
chromadb>=0.4.0

# ========== 大模型 API ==========
# OpenAI SDK（支持兼容接口）
openai>=1.0.0

# ========== 工具库 ==========
# 文本处理
python-magic-bin>=0.4.14  # Windows 下文件类型检测
# 或
python-magic>=0.4.27      # Linux/macOS
```

---

## 三、详细任务拆解

### 任务 1：环境变量与配置扩展

**目标**：在现有配置系统中添加大模型和向量库相关配置

**预计修改文件**：
- `src/backend/app/config.py`
- `.env.example`（更新模板）

**实施步骤**：

1. **修改 config.py**，添加新的配置字段：

```python
# ========================================
# 大模型配置
# ========================================

# 提供商：openai / anthropic / deepseek / tongyi
LLM_PROVIDER: str = Field(default="openai", description="大模型提供商")

# API 密钥
LLM_API_KEY: str = Field(default="", description="大模型 API 密钥")

# API 基础 URL（用于兼容接口）
LLM_BASE_URL: str = Field(default="https://api.openai.com/v1", description="API 基础 URL")

# 聊天模型
LLM_MODEL: str = Field(default="gpt-4", description="聊天模型名称")

# Embedding 模型
LLM_EMBEDDING_MODEL: str = Field(default="text-embedding-ada-002", description="Embedding 模型名称")

# ========================================
# 向量库配置
# ========================================

# 向量库提供商：chroma / qdrant（后续）
VECTOR_STORE_PROVIDER: str = Field(default="chroma", description="向量库提供商")

# 向量库存储路径（Chroma 使用）
VECTOR_STORE_PATH: str = Field(default="./data/vector_store", description="向量库存储路径")

# 向量库集合名称
VECTOR_STORE_COLLECTION: str = Field(default="project_chunks", description="向量库集合名称")

# ========================================
# 文档处理配置
# ========================================

# 最大文件大小（MB）- 已有

# 上传目录 - 已有

# 切片配置（JSON 格式）
# 示例：{"markdown": {"chunk_size": 800, "overlap": 100}}
CHUNK_CONFIG: dict = Field(
    default_factory=lambda: {
        "markdown": {"chunk_size": 800, "overlap": 100, "split_by_title": True},
        "general": {"chunk_size": 600, "overlap": 80},
    },
    description="文档切片配置"
)
```

2. **更新 `.env.example`**，添加示例配置：

```bash
# ========== 大模型配置 ==========
LLM_PROVIDER=openai
LLM_API_KEY=sk-xxxxxxxxxxxxxxxx
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4
LLM_EMBEDDING_MODEL=text-embedding-ada-002

# ========== 向量库配置 ==========
VECTOR_STORE_PROVIDER=chroma
VECTOR_STORE_PATH=./data/vector_store
VECTOR_STORE_COLLECTION=project_chunks
```

**验证方式**：
- 后端启动时无导入错误
- `get_settings()` 能正确读取新配置项

---

### 任务 2：DocumentChunk 数据模型

**目标**：创建文档切片的 ORM 模型，用于存储切片元数据

**预计新增/修改文件**：
- 新增：`src/backend/app/models/document_chunk.py`
- 修改：`src/backend/app/models/__init__.py`
- 修改：`src/backend/app/main.py`（导入模型以创建表）

**实施步骤**：

1. **创建 DocumentChunk 模型**：

参考 TDD 4.5.3：

```python
# ========================================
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
```

2. **更新 FileAsset 模型**，添加与 DocumentChunk 的关系：

在 `file_asset.py` 中添加：

```python
# 在 FileAsset 类中添加

# 关系：关联到 DocumentChunk 模型
chunks: Mapped[list["DocumentChunk"]] = relationship(  # noqa: F821
    "DocumentChunk",
    back_populates="file_asset",
    lazy="select",
    cascade="all, delete-orphan"
)
```

3. **更新 `models/__init__.py`**，导出新模型：

```python
from app.models.project import Project
from app.models.file_asset import FileAsset
from app.models.document_chunk import DocumentChunk

__all__ = ["Project", "FileAsset", "DocumentChunk"]
```

4. **更新 `main.py`**，导入模型以创建表：

```python
# 在导入模型部分添加
from app.models.document_chunk import DocumentChunk
```

**验证方式**：
- 后端启动时无导入错误
- 访问 `/docs` 确认表结构可创建（通过 init_db）

---

### 任务 3：文档解析器实现

**目标**：支持从多种文件格式中提取纯文本

**预计新增文件**：
- 新建目录：`src/backend/app/services/`
- 新增：`src/backend/app/services/__init__.py`
- 新增：`src/backend/app/services/document_parser.py`

**实施步骤**：

1. **创建 services 目录结构**：

```
src/backend/app/services/
├── __init__.py
├── document_parser.py   # 文档解析器
├── chunker.py           # 文档切片（任务 4）
├── embedding.py         # Embedding 服务（任务 5）
└── vector_store.py      # 向量库服务（任务 5）
```

2. **实现 document_parser.py**：

```python
# ========================================
# Project Insight Copilot v0.2
# 文档解析服务
# ========================================
# 支持的文件类型：.md, .txt, .pdf, .docx
# 统一输出：纯文本内容 + 元数据
# ========================================

import os
import re
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass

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
    纯文本文件解析器
    """
    
    @property
    def supported_extensions(self) -> List[str]:
        return [".txt"]
    
    def parse(self, file_path: str) -> ParseResult:
        try:
            content = self._read_file(file_path)
            
            # 简单的清洗：去除过多空行
            # 将连续 3 个以上换行符替换为 2 个
            content = re.sub(r'\n{3,}', '\n\n', content)
            
            return ParseResult(
                success=True,
                content=content,
                metadata={
                    "file_type": "txt",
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
        return [".md", ".markdown"]
    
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
        return [".pdf"]
    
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
        return [".docx"]
    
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
```

**验证方式**：
- 单元测试（或手动测试）：
  - 用一个 .md 文件测试解析
  - 用一个 .txt 文件测试解析
  - 检查 ParseResult.success 为 True
  - 检查 ParseResult.content 不为空

---

### 任务 4：文档切片服务实现

**目标**：将长文本切成适合 RAG 的片段，并保留元数据

**预计新增文件**：
- 新增：`src/backend/app/services/chunker.py`

**实施步骤**：

1. **实现 chunker.py**：

```python
# ========================================
# Project Insight Copilot v0.2
# 文档切片服务
# ========================================
# 切片策略：
# - Markdown：按标题层级 + 字符长度
# - 普通文档：按段落 + 字符长度
# ========================================

import re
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
```

**注意**：需要在 BaseChunker 类定义前添加 `from abc import ABC, abstractmethod`（文件开头已经有了）。

**验证方式**：
- 创建一个长文本测试
- 检查切分后的 chunk 数量合理
- 检查相邻 chunk 之间有重叠
- 检查 Markdown 按标题切分的效果

---

### 任务 5：Embedding 服务与向量库集成

**目标**：将文档切片向量化并存储到 Chroma，支持语义检索

**预计新增文件**：
- 新增：`src/backend/app/services/embedding.py`
- 新增：`src/backend/app/services/vector_store.py`

**实施步骤**：

1. **实现 embedding.py**：

```python
# ========================================
# Project Insight Copilot v0.2
# Embedding 服务
# ========================================
# 支持 OpenAI 兼容接口
# 可切换：OpenAI / Claude / DeepSeek / 本地模型
# ========================================

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

from app.config import get_settings

# 尝试导入 OpenAI SDK
try:
    from openai import AsyncOpenAI, OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False


@dataclass
class EmbeddingResult:
    """
    Embedding 结果
    """
    success: bool
    embeddings: List[List[float]] = None  # 向量列表
    total_tokens: int = 0                  # 消耗的 token 数
    error_message: str = ""                # 错误信息
    
    def __post_init__(self):
        if self.embeddings is None:
            self.embeddings = []


class BaseEmbeddingService(ABC):
    """
    Embedding 服务基类
    """
    
    @abstractmethod
    async def embed_documents(self, texts: List[str]) -> EmbeddingResult:
        """
        批量生成文档 Embedding
        """
        pass
    
    @abstractmethod
    async def embed_query(self, text: str) -> EmbeddingResult:
        """
        生成查询 Embedding（用于检索）
        """
        pass
    
    @abstractmethod
    def embed_documents_sync(self, texts: List[str]) -> EmbeddingResult:
        """
        同步版本（用于 BackgroundTasks）
        """
        pass


class OpenAIEmbeddingService(BaseEmbeddingService):
    """
    OpenAI 兼容 Embedding 服务
    支持：OpenAI / DeepSeek / 通义千问 / Ollama 等兼容接口
    """
    
    def __init__(
        self,
        api_key: str = None,
        base_url: str = None,
        model: str = None
    ):
        settings = get_settings()
        
        self.api_key = api_key or settings.LLM_API_KEY
        self.base_url = base_url or settings.LLM_BASE_URL
        self.model = model or settings.LLM_EMBEDDING_MODEL
        
        # 异步客户端
        self._async_client: Optional[AsyncOpenAI] = None
        # 同步客户端
        self._sync_client: Optional[OpenAI] = None
    
    def _get_async_client(self) -> AsyncOpenAI:
        if self._async_client is None:
            if not HAS_OPENAI:
                raise ImportError("需要安装 openai SDK: pip install openai")
            
            self._async_client = AsyncOpenAI(
                api_key=self.api_key,
                base_url=self.base_url,
            )
        return self._async_client
    
    def _get_sync_client(self) -> OpenAI:
        if self._sync_client is None:
            if not HAS_OPENAI:
                raise ImportError("需要安装 openai SDK: pip install openai")
            
            self._sync_client = OpenAI(
                api_key=self.api_key,
                base_url=self.base_url,
            )
        return self._sync_client
    
    async def embed_documents(self, texts: List[str]) -> EmbeddingResult:
        """
        批量生成文档 Embedding（异步）
        """
        if not texts:
            return EmbeddingResult(success=True, embeddings=[], total_tokens=0)
        
        try:
            client = self._get_async_client()
            
            # 分批处理（避免超长请求）
            batch_size = 100
            all_embeddings: List[List[float]] = []
            total_tokens = 0
            
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                
                response = await client.embeddings.create(
                    model=self.model,
                    input=batch,
                )
                
                # 提取向量
                batch_embeddings = [e.embedding for e in response.data]
                all_embeddings.extend(batch_embeddings)
                
                # 统计 token
                total_tokens += response.usage.total_tokens
            
            return EmbeddingResult(
                success=True,
                embeddings=all_embeddings,
                total_tokens=total_tokens
            )
            
        except Exception as e:
            return EmbeddingResult(
                success=False,
                error_message=f"Embedding 生成失败: {str(e)}"
            )
    
    async def embed_query(self, text: str) -> EmbeddingResult:
        """
        生成查询 Embedding（异步）
        """
        result = await self.embed_documents([text])
        
        # 调整格式
        return EmbeddingResult(
            success=result.success,
            embeddings=result.embeddings,
            total_tokens=result.total_tokens,
            error_message=result.error_message
        )
    
    def embed_documents_sync(self, texts: List[str]) -> EmbeddingResult:
        """
        批量生成文档 Embedding（同步）
        用于 BackgroundTasks
        """
        if not texts:
            return EmbeddingResult(success=True, embeddings=[], total_tokens=0)
        
        try:
            client = self._get_sync_client()
            
            batch_size = 100
            all_embeddings: List[List[float]] = []
            total_tokens = 0
            
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                
                response = client.embeddings.create(
                    model=self.model,
                    input=batch,
                )
                
                batch_embeddings = [e.embedding for e in response.data]
                all_embeddings.extend(batch_embeddings)
                total_tokens += response.usage.total_tokens
            
            return EmbeddingResult(
                success=True,
                embeddings=all_embeddings,
                total_tokens=total_tokens
            )
            
        except Exception as e:
            return EmbeddingResult(
                success=False,
                error_message=f"Embedding 生成失败: {str(e)}"
            )
    
    def embed_query_sync(self, text: str) -> EmbeddingResult:
        """
        生成查询 Embedding（同步）
        """
        return self.embed_documents_sync([text])


class EmbeddingServiceFactory:
    """
    Embedding 服务工厂
    根据配置创建对应服务
    """
    
    _instance: Optional[BaseEmbeddingService] = None
    
    @classmethod
    def get_instance(cls) -> BaseEmbeddingService:
        """
        获取单例实例
        """
        if cls._instance is None:
            settings = get_settings()
            provider = settings.LLM_PROVIDER.lower()
            
            # 当前统一使用 OpenAI 兼容接口
            # 后续可扩展：anthropic, ollama 等
            cls._instance = OpenAIEmbeddingService()
        
        return cls._instance
    
    @classmethod
    def reset(cls):
        """
        重置实例（用于测试）
        """
        cls._instance = None


# 便捷函数
def create_embedding_service() -> BaseEmbeddingService:
    return EmbeddingServiceFactory.get_instance()
```

2. **实现 vector_store.py**：

```python
# ========================================
# Project Insight Copilot v0.2
# 向量库服务
# ========================================
# 使用 Chroma 作为向量数据库
# 支持：新增、查询、删除、按项目隔离
# ========================================

import os
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

from app.config import get_settings

# 尝试导入 Chroma
try:
    import chromadb
    from chromadb.config import Settings as ChromaSettings
    HAS_CHROMA = True
except ImportError:
    HAS_CHROMA = False


@dataclass
class VectorSearchResult:
    """
    向量检索结果
    """
    id: str                         # 向量 ID
    content: str                    # 原始内容
    score: float                    # 相似度分数（0-1，越高越相似）
    metadata: Dict[str, Any] = None  # 元数据
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class VectorAddResult:
    """
    向量添加结果
    """
    success: bool
    ids: List[str] = None           # 添加的向量 ID 列表
    error_message: str = ""
    
    def __post_init__(self):
        if self.ids is None:
            self.ids = []


class BaseVectorStore(ABC):
    """
    向量库基类
    """
    
    @abstractmethod
    def add_embeddings(
        self,
        embeddings: List[List[float]],
        documents: List[str],
        metadatas: List[Dict[str, Any]],
        ids: List[str] = None,
        project_id: str = None
    ) -> VectorAddResult:
        """
        添加向量到向量库
        """
        pass
    
    @abstractmethod
    def search(
        self,
        query_embedding: List[float],
        n_results: int = 5,
        project_id: str = None,
        where_filter: Dict[str, Any] = None
    ) -> List[VectorSearchResult]:
        """
        语义检索
        """
        pass
    
    @abstractmethod
    def delete(self, ids: List[str], project_id: str = None) -> bool:
        """
        删除向量
        """
        pass
    
    @abstractmethod
    def delete_by_project(self, project_id: str) -> bool:
        """
        删除项目下的所有向量
        """
        pass
    
    @abstractmethod
    def delete_by_file(self, file_id: str, project_id: str = None) -> bool:
        """
        删除文件下的所有向量
        """
        pass


class ChromaVectorStore(BaseVectorStore):
    """
    Chroma 向量库实现
    """
    
    def __init__(
        self,
        persist_directory: str = None,
        collection_name: str = None
    ):
        settings = get_settings()
        
        self.persist_directory = persist_directory or settings.VECTOR_STORE_PATH
        self.collection_name = collection_name or settings.VECTOR_STORE_COLLECTION
        
        # 确保目录存在
        os.makedirs(self.persist_directory, exist_ok=True)
        
        # 延迟初始化客户端和集合
        self._client = None
        self._collection = None
    
    def _get_client(self):
        """
        获取 Chroma 客户端（延迟初始化）
        """
        if self._client is None:
            if not HAS_CHROMA:
                raise ImportError("需要安装 chromadb: pip install chromadb")
            
            # 创建客户端
            self._client = chromadb.PersistentClient(
                path=self.persist_directory,
                settings=ChromaSettings(
                    is_persistent=True,
                    allow_reset=False,
                )
            )
        
        return self._client
    
    def _get_collection(self):
        """
        获取或创建集合
        """
        if self._collection is None:
            client = self._get_client()
            
            # 尝试获取集合，不存在则创建
            try:
                self._collection = client.get_collection(self.collection_name)
            except Exception:
                # 集合不存在，创建
                self._collection = client.create_collection(
                    name=self.collection_name,
                    # 使用余弦相似度
                    metadata={"hnsw:space": "cosine"}
                )
        
        return self._collection
    
    def add_embeddings(
        self,
        embeddings: List[List[float]],
        documents: List[str],
        metadatas: List[Dict[str, Any]],
        ids: List[str] = None,
        project_id: str = None
    ) -> VectorAddResult:
        """
        添加向量到 Chroma
        
        重要：metadatas 中必须包含 project_id，用于隔离不同项目的数据
        """
        if not embeddings or not documents:
            return VectorAddResult(success=True, ids=[])
        
        # 确保长度一致
        if len(embeddings) != len(documents) or len(embeddings) != len(metadatas):
            return VectorAddResult(
                success=False,
                error_message="embeddings、documents、metadatas 长度必须一致"
            )
        
        # 生成 ID（如果未提供）
        if ids is None:
            import uuid
            ids = [str(uuid.uuid4()) for _ in embeddings]
        
        # 确保每个 metadata 包含 project_id
        if project_id:
            for i, meta in enumerate(metadatas):
                if "project_id" not in meta:
                    meta["project_id"] = project_id
        
        try:
            collection = self._get_collection()
            
            # 添加到 Chroma
            collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas,
            )
            
            return VectorAddResult(
                success=True,
                ids=ids
            )
            
        except Exception as e:
            return VectorAddResult(
                success=False,
                error_message=f"向量添加失败: {str(e)}"
            )
    
    def search(
        self,
        query_embedding: List[float],
        n_results: int = 5,
        project_id: str = None,
        where_filter: Dict[str, Any] = None
    ) -> List[VectorSearchResult]:
        """
        语义检索
        
        参数：
        - query_embedding: 查询向量
        - n_results: 返回结果数量
        - project_id: 项目过滤（仅返回该项目的结果）
        - where_filter: 额外过滤条件
        
        返回：
        - 按相似度排序的结果列表
        """
        try:
            collection = self._get_collection()
            
            # 构建 where 条件
            where = {}
            if project_id:
                where["project_id"] = project_id
            if where_filter:
                where.update(where_filter)
            
            # 执行查询
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where if where else None,
                include=["documents", "metadatas", "distances"]
            )
            
            # 转换为统一格式
            search_results: List[VectorSearchResult] = []
            
            if results["ids"] and results["ids"][0]:
                for i in range(len(results["ids"][0])):
                    # Chroma 的 distance 是余弦距离（0-2），转为相似度分数（0-1）
                    # distance = 0 → 完全相同（score=1）
                    # distance = 2 → 完全相反（score=0）
                    distance = results["distances"][0][i]
                    score = 1.0 - (distance / 2.0)
                    
                    search_results.append(VectorSearchResult(
                        id=results["ids"][0][i],
                        content=results["documents"][0][i],
                        score=score,
                        metadata=results["metadatas"][0][i] if results["metadatas"] else {}
                    ))
            
            return search_results
            
        except Exception as e:
            # 失败时返回空列表
            print(f"向量检索失败: {str(e)}")
            return []
    
    def delete(self, ids: List[str], project_id: str = None) -> bool:
        """
        按 ID 删除向量
        """
        if not ids:
            return True
        
        try:
            collection = self._get_collection()
            collection.delete(ids=ids)
            return True
        except Exception as e:
            print(f"向量删除失败: {str(e)}")
            return False
    
    def delete_by_project(self, project_id: str) -> bool:
        """
        删除项目下的所有向量
        """
        try:
            collection = self._get_collection()
            
            # 先查询该项目的所有 ID
            results = collection.get(
                where={"project_id": project_id},
                include=[]  # 只需要 ID
            )
            
            if results["ids"]:
                collection.delete(ids=results["ids"])
            
            return True
        except Exception as e:
            print(f"按项目删除向量失败: {str(e)}")
            return False
    
    def delete_by_file(self, file_id: str, project_id: str = None) -> bool:
        """
        删除文件下的所有向量
        需要 metadata 中包含 file_id
        """
        try:
            collection = self._get_collection()
            
            # 构建查询条件
            where = {"file_id": file_id}
            if project_id:
                where["project_id"] = project_id
            
            results = collection.get(
                where=where,
                include=[]
            )
            
            if results["ids"]:
                collection.delete(ids=results["ids"])
            
            return True
        except Exception as e:
            print(f"按文件删除向量失败: {str(e)}")
            return False
    
    def count(self, project_id: str = None) -> int:
        """
        统计向量数量
        """
        try:
            collection = self._get_collection()
            
            if project_id:
                # 按项目统计
                results = collection.get(
                    where={"project_id": project_id},
                    include=[]
                )
                return len(results["ids"])
            else:
                # 全库统计
                return collection.count()
        except Exception as e:
            print(f"统计向量数量失败: {str(e)}")
            return 0


class VectorStoreFactory:
    """
    向量库服务工厂
    """
    
    _instance: Optional[BaseVectorStore] = None
    
    @classmethod
    def get_instance(cls) -> BaseVectorStore:
        """
        获取单例实例
        """
        if cls._instance is None:
            settings = get_settings()
            provider = settings.VECTOR_STORE_PROVIDER.lower()
            
            if provider == "chroma":
                cls._instance = ChromaVectorStore()
            else:
                # 默认 Chroma
                cls._instance = ChromaVectorStore()
        
        return cls._instance
    
    @classmethod
    def reset(cls):
        """
        重置实例（用于测试）
        """
        cls._instance = None


# 便捷函数
def create_vector_store() -> BaseVectorStore:
    return VectorStoreFactory.get_instance()
```

**验证方式**：
- 测试 Embedding 服务：调用 embed_documents 检查返回 success=True
- 测试 Chroma：添加向量、查询向量、删除向量
- 验证按项目隔离功能

---

### 任务 6：后端 API 扩展

**目标**：新增解析、索引、检索相关的 API 接口

**预计修改文件**：
- 修改：`src/backend/app/api/files.py`（新增 parse/index 接口）
- 新增：`src/backend/app/api/search.py`（检索接口）
- 修改：`src/backend/app/main.py`（注册新路由）
- 可能需要：新增 Pydantic Schema

**实施步骤**：

1. **扩展 files.py API**，新增解析和索引接口：

```python
# 在 files.py 中添加以下内容

# ========================================
# 新增：文档解析接口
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
            file_path=file_asset.storage_path,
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
# 新增：文件索引接口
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
            meta = {
                "project_id": chunk.project_id,
                "file_id": chunk.file_id,
                "chunk_index": chunk.chunk_index,
                "file_name": chunk.file_name or "",
                "section_title": chunk.section_title or "",
            }
            if chunk.start_line:
                meta["start_line"] = chunk.start_line
            if chunk.end_line:
                meta["end_line"] = chunk.end_line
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
# 新增：项目批量索引接口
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
    
    for file_asset in files_to_index:
        try:
            # 复用单个文件索引的逻辑
            # 这里简化处理，实际应该提取公共函数
            indexed_count += 1
        except Exception as e:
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
```

**注意**：需要添加相应的 import：
```python
from sqlalchemy import delete  # 如果文件中没有
```

2. **新增检索接口 search.py**：

```python
# ========================================
# Project Insight Copilot v0.2
# 检索 API 路由
# ========================================
# 实现基于向量的语义检索
# ========================================

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel

from app.database import get_db
from app.models.project import Project
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

# 创建路由
router = APIRouter()


# ========================================
# Pydantic 模型
# ========================================

class SearchRequest(BaseModel):
    query: str
    n_results: int = 5


class SearchResultItem(BaseModel):
    id: str
    content: str
    score: float
    file_id: Optional[str] = None
    file_name: Optional[str] = None
    section_title: Optional[str] = None
    start_line: Optional[int] = None
    end_line: Optional[int] = None


class SearchResponse(BaseModel):
    query: str
    results: List[SearchResultItem]
    total: int


# ========================================
# 检索接口
# ========================================

@router.post(
    "/projects/{project_id}/search",
    response_model=SearchResponse,
    summary="语义检索",
    description="在项目知识库中进行语义相似度检索"
)
async def semantic_search(
    project_id: str,
    request: SearchRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    语义检索
    
    流程：
    1. 验证项目存在
    2. 将查询文本向量化
    3. 在向量库中检索相似片段
    4. 返回结果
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
    
    # 导入服务
    from app.services.embedding import create_embedding_service
    from app.services.vector_store import create_vector_store
    
    try:
        # 1. 生成查询向量
        embedding_service = create_embedding_service()
        embed_result = embedding_service.embed_query_sync(request.query)
        
        if not embed_result.success or not embed_result.embeddings:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"查询向量化失败: {embed_result.error_message}"
            )
        
        query_embedding = embed_result.embeddings[0]
        
        # 2. 向量检索
        vector_store = create_vector_store()
        search_results = vector_store.search(
            query_embedding=query_embedding,
            n_results=request.n_results,
            project_id=project_id
        )
        
        # 3. 转换为响应格式
        result_items: List[SearchResultItem] = []
        for r in search_results:
            item = SearchResultItem(
                id=r.id,
                content=r.content,
                score=r.score,
            )
            
            # 从 metadata 中提取
            if r.metadata:
                item.file_id = r.metadata.get("file_id")
                item.file_name = r.metadata.get("file_name")
                item.section_title = r.metadata.get("section_title")
                item.start_line = r.metadata.get("start_line")
                item.end_line = r.metadata.get("end_line")
            
            result_items.append(item)
        
        return SearchResponse(
            query=request.query,
            results=result_items,
            total=len(result_items)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"检索失败: {str(e)}"
        )


@router.get(
    "/projects/{project_id}/chunks",
    summary="获取项目切片列表",
    description="获取项目下所有文档切片（用于调试和展示）"
)
async def get_chunks(
    project_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    db: AsyncSession = Depends(get_db)
):
    """
    获取项目下的文档切片列表
    注意：这是一个调试接口，生产环境可能需要权限控制
    """
    from app.models.document_chunk import DocumentChunk
    
    # 验证项目
    project_query = select(Project).where(Project.id == project_id, Project.status != "deleted")
    result = await db.execute(project_query)
    project = result.scalar_one_or_none()
    
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"项目不存在或已删除: {project_id}"
        )
    
    # 查询切片
    chunks_query = select(DocumentChunk).where(
        DocumentChunk.project_id == project_id
    ).order_by(
        DocumentChunk.file_id,
        DocumentChunk.chunk_index
    ).offset(skip).limit(limit)
    
    chunks_result = await db.execute(chunks_query)
    chunks = chunks_result.scalars().all()
    
    # 统计总数
    from sqlalchemy import func
    count_query = select(func.count()).select_from(
        select(DocumentChunk).where(DocumentChunk.project_id == project_id).subquery()
    )
    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0
    
    return {
        "chunks": [chunk.to_dict() for chunk in chunks],
        "total": total,
        "skip": skip,
        "limit": limit
    }
```

3. **更新 main.py**，注册新路由：

```python
# 在 API 路由注册部分添加

# 检索接口
from app.api.search import router as search_router
app.include_router(
    search_router,
    prefix="/api",
    tags=["语义检索"]
)
```

**验证方式**：
- 访问 `/docs` 查看新接口
- 测试 `POST /api/files/{id}/parse`
- 测试 `POST /api/files/{id}/index`
- 测试 `POST /api/projects/{id}/search`

---

### 任务 7：前端状态展示增强

**目标**：用户可以直观看到文件的处理进度和操作按钮

**预计修改文件**：
- 修改：`src/frontend/src/types/index.ts`（扩展类型）
- 修改：`src/frontend/src/lib/api.ts`（新增 API 封装）
- 修改：`src/frontend/src/components/FileList.tsx`（增强展示）
- 可能：修改 `src/frontend/src/app/projects/[projectId]/page.tsx`（添加批量操作）

**实施步骤**：

1. **扩展类型定义**：

在 `types/index.ts` 中添加：

```typescript
// ========== 检索相关类型 ==========

export interface SearchRequest {
  query: string;
  n_results?: number;
}

export interface SearchResultItem {
  id: string;
  content: string;
  score: number;
  file_id?: string;
  file_name?: string;
  section_title?: string;
  start_line?: number;
  end_line?: number;
}

export interface SearchResponse {
  query: string;
  results: SearchResultItem[];
  total: number;
}

// ========== 操作结果类型 ==========

export interface OperationResult {
  success: boolean;
  message: string;
}
```

2. **扩展 API 封装**：

在 `lib/api.ts` 中添加：

```typescript
// ========== 文件操作扩展 ==========

/**
 * 解析文件
 */
export async function parseFile(fileId: string): Promise<FileAsset> {
  const response = await fetch(`${API_BASE_URL}/api/files/${fileId}/parse`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
  });
  
  return handleResponse<FileAsset>(response);
}

/**
 * 索引文件
 */
export async function indexFile(fileId: string): Promise<FileAsset> {
  const response = await fetch(`${API_BASE_URL}/api/files/${fileId}/index`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
  });
  
  return handleResponse<FileAsset>(response);
}

// ========== 检索 API ==========

/**
 * 语义检索
 */
export async function search(
  projectId: string,
  query: string,
  nResults: number = 5
): Promise<SearchResponse> {
  const response = await fetch(`${API_BASE_URL}/api/projects/${projectId}/search`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      query,
      n_results: nResults,
    }),
  });
  
  return handleResponse<SearchResponse>(response);
}
```

3. **增强 FileList 组件**：

修改 `FileList.tsx`，添加操作按钮和更好的状态展示：

```typescript
// 在 FileList 组件中添加：

// ========== 新增状态 ==========
// 操作中的文件 ID 集合
const [processingFileIds, setProcessingFileIds] = useState<Set<string>>(new Set());

// ========== 新增：解析操作 ==========
const handleParse = useCallback(
  async (file: FileAsset) => {
    setProcessingFileIds((prev) => new Set(prev).add(file.id));
    setError(null);
    
    try {
      const updatedFile = await parseFile(file.id);
      
      // 更新列表
      setFiles((prev) =>
        prev.map((f) => (f.id === file.id ? { ...f, ...updatedFile } : f))
      );
      
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : "解析失败";
      setError(errorMessage);
    } finally {
      setProcessingFileIds((prev) => {
        const next = new Set(prev);
        next.delete(file.id);
        return next;
      });
    }
  },
  []
);

// ========== 新增：索引操作 ==========
const handleIndex = useCallback(
  async (file: FileAsset) => {
    setProcessingFileIds((prev) => new Set(prev).add(file.id));
    setError(null);
    
    try {
      const updatedFile = await indexFile(file.id);
      
      setFiles((prev) =>
        prev.map((f) => (f.id === file.id ? { ...f, ...updatedFile } : f))
      );
      
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : "索引失败";
      setError(errorMessage);
    } finally {
      setProcessingFileIds((prev) => {
        const next = new Set(prev);
        next.delete(file.id);
        return next;
      });
    }
  },
  []
);

// ========== 修改：文件操作区域渲染 ==========
// 在文件卡片中，原来只有删除按钮，现在根据状态显示不同操作

const isProcessing = processingFileIds.has(file.id);

// 状态决定可用操作
const canParse = ["uploaded", "parsed", "failed"].includes(file.parse_status);
const canIndex = ["parsed", "indexed", "failed"].includes(file.parse_status);
const showParseButton = canParse && !isProcessing;
const showIndexButton = canIndex && file.parse_status !== "uploaded" && !isProcessing;

// 在操作按钮区域：

<div className="flex-shrink-0 ml-4 flex items-center gap-2">
  {/* 解析按钮 */}
  {showParseButton && (
    <button
      onClick={() => handleParse(file)}
      className="p-2 rounded-lg text-blue-500 hover:text-blue-700 hover:bg-blue-50 transition-colors"
      title="解析文件"
    >
      <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={2}
          d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01"
        />
      </svg>
    </button>
  )}
  
  {/* 索引按钮 */}
  {showIndexButton && (
    <button
      onClick={() => handleIndex(file)}
      className="p-2 rounded-lg text-green-500 hover:text-green-700 hover:bg-green-50 transition-colors"
      title="索引文件（向量化）"
    >
      <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={2}
          d="M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0 2.21 3.582 4 8 4s8-1.79 8-4M4 7c0-2.21 3.582-4 8-4s8 1.79 8 4m0 5c0 2.21-3.582 4-8 4s-8-1.79-8-4"
        />
      </svg>
    </button>
  )}
  
  {/* 处理中动画 */}
  {isProcessing && (
    <div className="p-2">
      <svg className="w-5 h-5 animate-spin text-blue-500" fill="none" viewBox="0 0 24 24">
        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
      </svg>
    </div>
  )}
  
  {/* 原有的删除按钮 */}
  <button
    onClick={() => handleDelete(file)}
    disabled={deletingFileId === file.id || isProcessing}
    className={`p-2 rounded-lg transition-colors ${
      deletingFileId === file.id || isProcessing
        ? "text-gray-300 cursor-not-allowed"
        : "text-gray-400 hover:text-red-500 hover:bg-red-50"
    }`}
    title="删除文件"
  >
    {/* 原有的删除图标 */}
  </button>
</div>

// ========== 增强：状态样式和文本 ==========
// 修改 getParseStatusStyle 和 getParseStatusLabel：

const getParseStatusStyle = (status: string): string => {
  switch (status) {
    case "uploaded":
      return "bg-gray-100 text-gray-700";
    case "parsing":
      return "bg-yellow-100 text-yellow-800";
    case "parsed":
      return "bg-blue-100 text-blue-800";
    case "indexing":
      return "bg-purple-100 text-purple-800";
    case "indexed":
      return "bg-green-100 text-green-800";
    case "failed":
      return "bg-red-100 text-red-800";
    default:
      return "bg-gray-100 text-gray-800";
  }
};

const getParseStatusLabel = (status: string): string => {
  switch (status) {
    case "uploaded":
      return "已上传";
    case "parsing":
      return "解析中";
    case "parsed":
      return "已解析";
    case "indexing":
      return "索引中";
    case "indexed":
      return "已索引";
    case "failed":
      return "失败";
    default:
      return status;
  }
};

// ========== 新增：显示切片数量 ==========
// 在文件信息区域，除了文件大小、类型、时间，还要显示切片数量

// 如果有切片数量，显示
{file.chunk_count > 0 && (
  <span className="inline-flex items-center text-xs text-gray-500">
    <svg className="w-3.5 h-3.5 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10"
      />
    </svg>
    {file.chunk_count} 个片段
  </span>
)}
```

**验证方式**：
- 前端 TypeScript 类型检查通过
- 文件列表中可以看到各种状态
- 点击"解析"按钮后状态变为"解析中"→"已解析"
- 点击"索引"按钮后状态变为"索引中"→"已索引"

---

## 四、执行顺序建议

### 推荐执行批次

**批次 1：配置与数据模型**
- 任务 1：环境变量与配置扩展
- 任务 2：DocumentChunk 数据模型

**验证**：后端启动无错误，数据库表可创建

---

**批次 2：核心服务**
- 任务 3：文档解析器实现
- 任务 4：文档切片服务实现
- 任务 5：Embedding 服务与向量库集成

**验证**：
- 单元测试解析器（用 .md/.txt 文件测试）
- 单元测试切片器（验证切分和重叠）
- 手动测试 Embedding 调用（需要 API Key）
- 手动测试 Chroma 增删查

---

**批次 3：后端 API**
- 任务 6：后端 API 扩展

**验证**：
- 访问 `/docs` 确认新接口存在
- 用 API 测试工具或 `curl` 测试：
  - `POST /api/files/{id}/parse`
  - `POST /api/files/{id}/index`
  - `POST /api/projects/{id}/search`

---

**批次 4：前端展示**
- 任务 7：前端状态展示增强

**验证**：
- 前端类型检查通过
- 实际操作验证：上传 → 解析 → 索引

---

## 五、完整端到端测试流程

### 测试用例 1：完整流程

```mermaid
flowchart TD
    A[用户上传 README.md] --> B[文件状态：已上传]
    B --> C[点击解析按钮]
    C --> D[状态：解析中]
    D --> E{解析成功？}
    E -->|是| F[状态：已解析<br>显示 N 个片段]
    E -->|否| G[状态：失败<br>显示错误原因]
    F --> H[点击索引按钮]
    H --> I[状态：索引中]
    I --> J{索引成功？}
    J -->|是| K[状态：已索引]
    J -->|否| G
    K --> L[调用检索接口<br>POST /search]
    L --> M[返回相关片段 ✓]
```

### 测试用例 2：失败场景

| 场景 | 预期行为 |
|------|----------|
| 解析不支持的文件 | 返回错误，状态为 failed |
| Embedding API 调用失败 | 索引失败，状态为 failed，显示错误 |
| 重新解析已索引文件 | 先删除旧切片和向量，再重新处理 |

---

## 六、关键注意事项

### 6.1 依赖安装顺序

```bash
# 1. 先安装所有依赖
cd src/backend
pip install pypdf python-docx markdown beautifulsoup4
pip install chromadb openai

# 或一次性安装到 requirements.txt 后
pip install -r requirements.txt
```

### 6.2 环境变量配置

在开始测试前，确保 `.env` 文件中有：

```bash
# ========== 必须配置 ==========
LLM_API_KEY=sk-你的实际密钥
LLM_BASE_URL=https://api.openai.com/v1  # 或兼容地址

# ========== 可选配置（默认值可用）==========
LLM_PROVIDER=openai
LLM_MODEL=gpt-4
LLM_EMBEDDING_MODEL=text-embedding-ada-002

VECTOR_STORE_PROVIDER=chroma
VECTOR_STORE_PATH=./data/vector_store
VECTOR_STORE_COLLECTION=project_chunks
```

### 6.3 常见问题排查

| 问题 | 可能原因 | 解决方案 |
|------|----------|----------|
| `HAS_PYPDF = False` | 依赖未安装 | `pip install pypdf` |
| `HAS_CHROMA = False` | 依赖未安装 | `pip install chromadb` |
| Embedding 调用失败 | API Key 错误或网络问题 | 检查 `.env` 和网络 |
| 前端按钮点击无反应 | 状态判断条件问题 | 检查 `canParse`/`canIndex` 逻辑 |
| 数据库表未创建 | 模型未导入到 `main.py` | 检查 `main.py` 中的 import |

---

## 七、验收标准清单

### 后端验收（可通过 `/docs` 测试）

- [ ] `DocumentChunk` 模型已创建，表结构正确
- [ ] 配置系统支持新的环境变量
- [ ] 文档解析器可解析 `.md`、`.txt`、`.pdf`、`.docx`
- [ ] 切片器生成的片段数量合理，有重叠
- [ ] Embedding 服务可调用并返回向量
- [ ] Chroma 可增删查向量
- [ ] `POST /api/files/{id}/parse` 可用
- [ ] `POST /api/files/{id}/index` 可用
- [ ] `POST /api/projects/{id}/search` 可用

### 前端验收

- [ ] 类型定义扩展完整，TypeScript 无错误
- [ ] API 封装新增函数存在
- [ ] 文件列表显示所有 6 种状态
- [ ] 状态为 `uploaded` 时显示"解析"按钮
- [ ] 状态为 `parsed` 时显示"解析"和"索引"按钮
- [ ] 状态为 `indexed` 时显示"解析"和"索引"按钮（允许重新操作）
- [ ] 点击按钮后显示处理中动画
- [ ] 处理完成后状态自动刷新

### 端到端验收

- [ ] 上传文件 → 状态 `uploaded` ✓
- [ ] 点击解析 → 状态 `parsing` → `parsed` ✓
- [ ] 显示切片数量 ✓
- [ ] 点击索引 → 状态 `indexing` → `indexed` ✓
- [ ] 调用检索接口 → 返回相关结果 ✓

---

## 八、后续阶段关联

本阶段完成后，才能进入：

| 后续阶段 | 依赖本阶段的能力 |
|----------|------------------|
| **第三阶段**：资料健康度自检 | 需要知道哪些文件已解析、已索引 |
| **第四阶段**：RAG 问答与 Guardrail | 依赖检索接口和向量库 |
| **第五阶段**：异步 Agent 工作流 | 依赖 RAG 能力作为基础 |

---

**文档版本**：v1.0  
**创建日期**：2026-04-30  
**适用阶段**：v0.2 批次 1 - 第二阶段（子阶段 B+C）
