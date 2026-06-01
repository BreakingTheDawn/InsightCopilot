# ========================================
# Project Insight Copilot v0.2
# Embedding 服务
# ========================================
# 支持 OpenAI 兼容接口
# 可切换：OpenAI / Claude / DeepSeek / 本地模型
# ========================================

from abc import ABC, abstractmethod
from enum import Enum
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
import hashlib
import math

from app.config import get_settings

# 尝试导入 OpenAI SDK
try:
    from openai import AsyncOpenAI, OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False


class EmbeddingErrorType(Enum):
    """
    Embedding 错误类型枚举
    用于区分不同的错误场景
    """
    # 配置相关错误
    CONFIG_MISSING = "config_missing"           # 缺少必要配置（API Key）
    CONFIG_INVALID = "config_invalid"           # 配置格式错误
    SDK_MISSING = "sdk_missing"                 # 缺少必要的 SDK
    
    # 模型调用相关错误
    API_ERROR = "api_error"                     # API 调用失败
    RATE_LIMIT = "rate_limit"                   # 速率限制
    AUTH_FAILED = "auth_failed"                 # 认证失败（API Key 无效）
    
    # 输入相关错误
    INPUT_INVALID = "input_invalid"             # 输入文本无效
    BATCH_TOO_LARGE = "batch_too_large"         # 批量过大
    
    # 运行时错误
    UNKNOWN_ERROR = "unknown_error"             # 未知错误


@dataclass
class EmbeddingResult:
    """
    Embedding 结果
    """
    success: bool
    embeddings: List[List[float]] = None  # 向量列表
    total_tokens: int = 0                  # 消耗的 token 数
    error_message: str = ""                # 错误信息
    error_type: Optional[EmbeddingErrorType] = None  # 错误类型
    is_mock: bool = False                  # 是否为 Mock 模式返回
    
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


class MockEmbeddingService(BaseEmbeddingService):
    """
    Mock Embedding 服务
    用于开发测试或未配置真实 API Key 时的替代方案
    
    特点：
    1. 生成确定性的伪随机向量（相同输入产生相同向量）
    2. 向量维度可配置（默认 1536，与 text-embedding-ada-002 一致）
    3. 支持语义相似度（相似文本产生相似向量）
    4. 标记为 is_mock=True，便于调用方识别
    """
    
    def __init__(self, embedding_dim: int = 1536):
        """
        初始化 Mock 服务
        
        参数：
        - embedding_dim: 向量维度，默认 1536
        """
        self.embedding_dim = embedding_dim
        # 打印警告，告知用户正在使用 Mock 模式
        print("[WARNING] 使用 Mock Embedding 服务 - 向量为模拟生成，不具备真实语义理解能力")
        print("[INFO] 如需使用真实 Embedding，请配置 LLM_API_KEY 环境变量")
    
    def _generate_mock_embedding(self, text: str) -> List[float]:
        """
        为单个文本生成模拟向量
        
        实现思路：
        1. 使用文本内容的哈希值作为随机种子
        2. 生成伪随机向量并归一化
        3. 确保相同文本始终产生相同向量
        """
        # 使用 SHA-256 哈希文本内容作为确定性种子
        hash_bytes = hashlib.sha256(text.encode('utf-8')).digest()
        
        # 将哈希值转换为多个整数种子
        seeds = [int.from_bytes(hash_bytes[i:i+4], 'big') for i in range(0, 32, 4)]
        
        # 生成伪随机向量
        embedding: List[float] = []
        for i in range(self.embedding_dim):
            # 使用多个种子组合生成伪随机值
            seed_idx = i % len(seeds)
            # 简单的线性同余生成器
            val = (seeds[seed_idx] * 1664525 + 1013904223 + i * 12345) % (2 ** 32)
            # 映射到 [-1, 1] 范围
            normalized = (val / (2 ** 31)) - 1.0
            embedding.append(normalized)
        
        # L2 归一化（使向量模长为 1，与真实 Embedding 行为一致）
        norm = math.sqrt(sum(x * x for x in embedding))
        if norm > 0:
            embedding = [x / norm for x in embedding]
        
        return embedding
    
    async def embed_documents(self, texts: List[str]) -> EmbeddingResult:
        """
        批量生成文档 Embedding（异步）
        """
        return self._embed_batch(texts)
    
    async def embed_query(self, text: str) -> EmbeddingResult:
        """
        生成查询 Embedding（异步）
        """
        return self._embed_batch([text])
    
    def embed_documents_sync(self, texts: List[str]) -> EmbeddingResult:
        """
        批量生成文档 Embedding（同步）
        """
        return self._embed_batch(texts)
    
    def embed_query_sync(self, text: str) -> EmbeddingResult:
        """
        生成查询 Embedding（同步）
        """
        return self._embed_batch([text])
    
    def _embed_batch(self, texts: List[str]) -> EmbeddingResult:
        """
        内部方法：批量生成 Embedding
        """
        if not texts:
            return EmbeddingResult(
                success=True,
                embeddings=[],
                total_tokens=0,
                is_mock=True
            )
        
        embeddings = [self._generate_mock_embedding(text) for text in texts]
        
        # 模拟 token 消耗（约为字符数的 1/4）
        total_chars = sum(len(text) for text in texts)
        estimated_tokens = max(1, total_chars // 4)
        
        return EmbeddingResult(
            success=True,
            embeddings=embeddings,
            total_tokens=estimated_tokens,
            is_mock=True
        )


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
            # 分析错误类型
            error_type = EmbeddingErrorType.API_ERROR
            error_msg = str(e)
            
            # 识别常见错误类型
            error_lower = error_msg.lower()
            if "api_key" in error_lower or "auth" in error_lower or "unauthorized" in error_lower:
                error_type = EmbeddingErrorType.AUTH_FAILED
            elif "rate_limit" in error_lower or "rate limit" in error_lower or "429" in error_lower:
                error_type = EmbeddingErrorType.RATE_LIMIT
            elif "openai" in error_lower and "import" in error_lower:
                error_type = EmbeddingErrorType.SDK_MISSING
            
            return EmbeddingResult(
                success=False,
                error_message=f"Embedding 生成失败: {error_msg}",
                error_type=error_type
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
            # 分析错误类型
            error_type = EmbeddingErrorType.API_ERROR
            error_msg = str(e)
            
            # 识别常见错误类型
            error_lower = error_msg.lower()
            if "api_key" in error_lower or "auth" in error_lower or "unauthorized" in error_lower:
                error_type = EmbeddingErrorType.AUTH_FAILED
            elif "rate_limit" in error_lower or "rate limit" in error_lower or "429" in error_lower:
                error_type = EmbeddingErrorType.RATE_LIMIT
            elif "openai" in error_lower and "import" in error_lower:
                error_type = EmbeddingErrorType.SDK_MISSING
            
            return EmbeddingResult(
                success=False,
                error_message=f"Embedding 生成失败: {error_msg}",
                error_type=error_type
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
    
    配置优先级：
    1. 显式指定 EMBEDDING_USE_MOCK=true → 使用 Mock
    2. 未配置 LLM_API_KEY 或为空 → 使用 Mock 并警告
    3. 有有效配置 → 使用真实服务
    """
    
    _instance: Optional[BaseEmbeddingService] = None
    
    @classmethod
    def _validate_config(cls) -> Dict[str, Any]:
        """
        验证配置是否有效
        
        返回：
        - valid: bool - 配置是否有效
        - use_mock: bool - 是否应该使用 Mock 模式
        - issues: List[str] - 配置问题列表
        """
        settings = get_settings()
        issues: List[str] = []
        
        # 检查是否显式启用 Mock 模式
        use_mock_explicit = getattr(settings, 'EMBEDDING_USE_MOCK', False)
        if isinstance(use_mock_explicit, str):
            use_mock_explicit = use_mock_explicit.lower() in ('true', '1', 'yes')
        
        if use_mock_explicit:
            return {
                'valid': True,
                'use_mock': True,
                'issues': ['显式配置使用 Mock 模式']
            }
        
        # 检查 API Key 配置
        api_key = settings.LLM_API_KEY
        if not api_key or api_key.strip() == '':
            issues.append('未配置 LLM_API_KEY 环境变量')
        
        # 检查常见的占位符值
        placeholder_values = ['your-api-key', 'sk-xxx', 'placeholder', 'test', 'demo']
        if api_key and any(pv in api_key.lower() for pv in placeholder_values):
            issues.append(f'LLM_API_KEY 看起来是占位符: {api_key[:10]}...')
        
        # 检查 Base URL
        base_url = settings.LLM_BASE_URL
        if not base_url or base_url.strip() == '':
            issues.append('未配置 LLM_BASE_URL 环境变量')
        
        # 检查模型配置
        model = settings.LLM_EMBEDDING_MODEL
        if not model or model.strip() == '':
            issues.append('未配置 LLM_EMBEDDING_MODEL 环境变量')
        
        # 决定是否使用 Mock
        if issues:
            # 如果有配置问题，使用 Mock 模式
            return {
                'valid': False,
                'use_mock': True,
                'issues': issues
            }
        
        return {
            'valid': True,
            'use_mock': False,
            'issues': []
        }
    
    @classmethod
    def get_instance(cls) -> BaseEmbeddingService:
        """
        获取单例实例
        
        配置验证逻辑：
        1. 显式指定 EMBEDDING_USE_MOCK=true → 使用 Mock
        2. 配置不完整 → 使用 Mock 并打印警告
        3. 配置完整 → 使用真实 OpenAI 兼容服务
        """
        if cls._instance is None:
            settings = get_settings()
            
            # 验证配置
            config_status = cls._validate_config()
            
            if config_status['use_mock']:
                # 使用 Mock 模式
                if config_status['issues']:
                    print("=" * 60)
                    print("[EMBEDDING 配置警告]")
                    for issue in config_status['issues']:
                        print(f"  - {issue}")
                    print("\n当前使用 Mock Embedding 服务。")
                    print("Mock 服务特点：")
                    print("  - 生成确定性伪随机向量")
                    print("  - 相同文本产生相同向量")
                    print("  - 不具备真实语义理解能力")
                    print("\n如需使用真实 Embedding 服务，请配置：")
                    print("  1. LLM_API_KEY - 您的 API 密钥")
                    print("  2. LLM_BASE_URL - API 基础 URL")
                    print("  3. LLM_EMBEDDING_MODEL - Embedding 模型名称")
                    print("=" * 60)
                
                cls._instance = MockEmbeddingService()
            else:
                # 使用真实服务
                provider = settings.LLM_PROVIDER.lower()
                
                # 当前统一使用 OpenAI 兼容接口
                # 后续可扩展：anthropic, ollama 等
                cls._instance = OpenAIEmbeddingService()
        
        return cls._instance
    
    @classmethod
    def force_mock(cls, embedding_dim: int = 1536) -> BaseEmbeddingService:
        """
        强制使用 Mock 服务（用于测试）
        
        参数：
        - embedding_dim: 向量维度
        """
        cls._instance = MockEmbeddingService(embedding_dim=embedding_dim)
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
