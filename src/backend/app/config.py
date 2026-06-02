# ========================================
# Project Insight Copilot v0.2
# 配置管理
# ========================================
# 使用 pydantic-settings 从环境变量加载配置
# ========================================

from functools import lru_cache
from typing import Optional, List, Dict, Any
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator

from app.file_contract import normalize_allowed_extensions


class Settings(BaseSettings):
    """
    应用配置类
    从环境变量或 .env 文件加载配置
    """

    # ----------------------------------------
    # 应用基本配置
    # ----------------------------------------
    APP_NAME: str = "Project Insight Copilot"
    APP_VERSION: str = "0.2.0"
    DEBUG: bool = Field(default=True, description="是否开启调试模式")

    # ----------------------------------------
    # 数据库配置
    # ----------------------------------------
    DATABASE_URL: str = Field(
        default="sqlite+aiosqlite:///./data/insight_copilot.db",
        description="数据库连接 URL（SQLite 异步使用 sqlite+aiosqlite:///）"
    )

    # ----------------------------------------
    # CORS 配置
    # ----------------------------------------
    CORS_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "http://127.0.0.1:3000"],
        description="允许的跨域来源"
    )

    # ----------------------------------------
    # 文件存储配置
    # ----------------------------------------
    UPLOAD_DIR: str = Field(default="./data/uploads", description="上传文件存储目录")
    MAX_FILE_SIZE_MB: int = Field(default=50, description="单个文件最大大小（MB）")
    ALLOWED_FILE_TYPES: List[str] = Field(
        default_factory=lambda: [
            ".md",
            ".txt",
            ".pdf",
            ".docx",
            ".py",
            ".js",
            ".ts",
            ".tsx",
            ".jsx",
            ".json",
            ".yaml",
            ".yml",
        ],
        description="允许上传的文件扩展名",
    )

    @field_validator("ALLOWED_FILE_TYPES")
    @classmethod
    def validate_allowed_file_types(cls, extensions: List[str]) -> List[str]:
        """Keep the configured upload allowlist inside parser capabilities."""
        return normalize_allowed_extensions(extensions)

    # ========================================
    # 大模型配置（统一接口）
    # ========================================
    # 提供商：openai / anthropic / deepseek / tongyi
    LLM_PROVIDER: str = Field(default="openai", description="大模型提供商")

    # API 密钥
    LLM_API_KEY: str = Field(default="", description="大模型 API 密钥")

    # API 基础 URL（用于兼容接口）
    LLM_BASE_URL: str = Field(
        default="https://api.openai.com/v1",
        description="API 基础 URL"
    )

    # 聊天模型
    LLM_MODEL: str = Field(default="gpt-4", description="聊天模型名称")

    # Embedding 模型
    LLM_EMBEDDING_MODEL: str = Field(
        default="text-embedding-ada-002",
        description="Embedding 模型名称"
    )
    
    # Embedding Mock 模式（开发测试用）
    # 设置为 true 时，将使用模拟向量，不调用真实 API
    EMBEDDING_USE_MOCK: bool = Field(
        default=False,
        description="是否使用 Mock Embedding 服务（开发测试用）"
    )

    # ----------------------------------------
    # 大模型配置（旧版兼容，保留用于过渡）
    # ----------------------------------------
    OPENAI_API_KEY: Optional[str] = Field(default=None, description="OpenAI API Key（兼容旧版）")
    OPENAI_BASE_URL: Optional[str] = Field(default=None, description="OpenAI Base URL（兼容旧版）")
    OPENAI_MODEL: str = Field(default="gpt-4-turbo-preview", description="OpenAI 模型名称（兼容旧版）")
    ANTHROPIC_API_KEY: Optional[str] = Field(default=None, description="Anthropic API Key")
    DEEPSEEK_API_KEY: Optional[str] = Field(default=None, description="DeepSeek API Key")
    DASHSCOPE_API_KEY: Optional[str] = Field(default=None, description="DashScope API Key")

    # ========================================
    # 向量库配置
    # ========================================
    # 向量库提供商：chroma / qdrant（后续）
    VECTOR_STORE_PROVIDER: str = Field(default="chroma", description="向量库提供商")

    # 向量库存储路径（Chroma 使用）
    VECTOR_STORE_PATH: str = Field(
        default="./data/vector_store",
        description="向量库存储路径"
    )

    # 向量库集合名称
    VECTOR_STORE_COLLECTION: str = Field(
        default="project_chunks",
        description="向量库集合名称"
    )

    # ----------------------------------------
    # 向量数据库配置（旧版兼容）
    # ----------------------------------------
    CHROMA_PERSIST_DIR: str = Field(default="./data/chroma", description="Chroma 向量库存储目录（兼容旧版）")

    # ========================================
    # 文档处理配置
    # ========================================
    # 切片配置（JSON 格式）
    # 示例：{"markdown": {"chunk_size": 800, "overlap": 100}}
    CHUNK_CONFIG: Dict[str, Any] = Field(
        default_factory=lambda: {
            "markdown": {
                "chunk_size": 800,
                "overlap": 100,
                "split_by_title": True,
            },
            "general": {
                "chunk_size": 600,
                "overlap": 80,
            },
        },
        description="文档切片配置"
    )

    # ========================================
    # RAG 配置
    # ========================================
    # 向量检索返回的最大片段数
    RAG_TOP_K: int = Field(
        default=5,
        description="RAG 向量检索返回的最大片段数"
    )

    # 最小相似度阈值（低于此值的片段将被过滤）
    RAG_MIN_SIMILARITY_THRESHOLD: float = Field(
        default=0.6,
        description="RAG 检索的最小相似度阈值"
    )

    # 认为证据充足的最小片段数
    RAG_SUFFICIENT_CHUNK_COUNT: int = Field(
        default=2,
        description="认为证据充足的最小片段数"
    )

    # 认为证据充足的平均相似度
    RAG_SUFFICIENT_AVG_SIMILARITY: float = Field(
        default=0.7,
        description="认为证据充足的平均相似度"
    )

    # ========================================
    # 候选文件召回配置（P1-3: 权重配置化）
    # ========================================
    # 最大候选文件数
    RECALL_MAX_CANDIDATE_FILES: int = Field(
        default=3,
        description="召回的最大候选文件数"
    )
    
    # 小文件阈值（字节）
    RECALL_SMALL_FILE_THRESHOLD: int = Field(
        default=50 * 1024,  # 50 KB
        description="小文件阈值（字节），小于此值的文件完整读取"
    )
    
    # 中等文件阈值（字节）
    RECALL_MEDIUM_FILE_THRESHOLD: int = Field(
        default=200 * 1024,  # 200 KB
        description="中等文件阈值（字节），大于此值的文件需要切片"
    )
    
    # 大文件切片行数
    RECALL_LARGE_FILE_CHUNK_LINES: int = Field(
        default=300,
        description="大文件每个切片的行数"
    )
    
    # 大文件切片重叠行数
    RECALL_LARGE_FILE_CHUNK_OVERLAP: int = Field(
        default=30,
        description="大文件切片之间的重叠行数"
    )
    
    # 每个大文件最多返回的切片数
    RECALL_MAX_SLICES_PER_FILE: int = Field(
        default=3,
        description="每个大文件最多返回的切片数"
    )
    
    # 关键词匹配权重
    RECALL_KEYWORD_MATCH_WEIGHT: float = Field(
        default=0.6,
        description="关键词召回结果的权重"
    )
    
    # 向量匹配权重
    RECALL_VECTOR_MATCH_WEIGHT: float = Field(
        default=0.4,
        description="向量召回结果的权重"
    )
    
    # 文件名精确匹配加分
    RECALL_FILENAME_EXACT_MATCH_BONUS: float = Field(
        default=0.3,
        description="文件名精确匹配的额外加分"
    )
    
    # 文件路径匹配加分
    RECALL_PATH_MATCH_BONUS: float = Field(
        default=0.2,
        description="文件路径匹配的额外加分"
    )
    
    # 代码文件优先级加分
    RECALL_CODE_FILE_PRIORITY_BONUS: float = Field(
        default=0.2,
        description="代码文件的优先级额外加分"
    )
    
    # 向量检索结果数量
    RECALL_VECTOR_SEARCH_TOP_K: int = Field(
        default=10,
        description="向量检索返回的结果数量"
    )

    # ========================================
    # 重试机制配置
    # ========================================
    # API 调用最大重试次数
    API_MAX_RETRIES: int = Field(
        default=3,
        description="API 调用最大重试次数"
    )

    # 重试初始等待时间（秒）
    API_RETRY_INITIAL_WAIT: float = Field(
        default=1.0,
        description="重试初始等待时间（秒）"
    )

    # 重试最大等待时间（秒）
    API_RETRY_MAX_WAIT: float = Field(
        default=10.0,
        description="重试最大等待时间（秒）"
    )

    # 需要重试的 HTTP 状态码
    API_RETRY_STATUS_CODES: List[int] = Field(
        default=[429, 500, 502, 503, 504],
        description="需要重试的 HTTP 状态码"
    )

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
        "extra": "ignore",
    }


@lru_cache
def get_settings() -> Settings:
    """
    获取配置单例
    使用 lru_cache 确保配置只加载一次
    """
    return Settings()
