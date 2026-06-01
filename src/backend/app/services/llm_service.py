# ========================================
# Project Insight Copilot v0.2
# LLM 服务 - 大模型聊天接口封装
# ========================================
# 支持 OpenAI 兼容接口
# 可切换：OpenAI / Claude / DeepSeek / 通义千问 / 本地模型
# ========================================
# 改进项：
# - 添加日志记录
# - 改进 Mock 服务：解析真实检索内容并生成有意义的回答
# ========================================

import logging
import re
from abc import ABC, abstractmethod
from enum import Enum
from typing import List, Optional, Dict, Any, Tuple
from dataclasses import dataclass

from app.config import get_settings

# 尝试导入 OpenAI SDK
try:
    from openai import AsyncOpenAI, OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False


# ========================================
# 日志配置
# ========================================
logger = logging.getLogger(__name__)


# ========================================
# 解析检索内容的数据类
# ========================================

@dataclass
class ParsedReference:
    """
    解析后的参考资料
    """
    index: int
    file_name: Optional[str]
    line_range: Optional[str]
    similarity: float
    content: str


@dataclass
class ParsedRAGContext:
    """
    解析后的 RAG 上下文
    """
    question: str
    evidence_level: str
    chunk_count: int
    sufficient: bool
    reason: Optional[str]
    references: List[ParsedReference]
    has_valid_references: bool


class LLMErrorType(Enum):
    """
    LLM 错误类型枚举
    用于区分不同的错误场景
    """
    CONFIG_MISSING = "config_missing"
    CONFIG_INVALID = "config_invalid"
    SDK_MISSING = "sdk_missing"
    API_ERROR = "api_error"
    RATE_LIMIT = "rate_limit"
    AUTH_FAILED = "auth_failed"
    INPUT_INVALID = "input_invalid"
    UNKNOWN_ERROR = "unknown_error"


@dataclass
class LLMMessage:
    """
    聊天消息数据类
    用于构建对话上下文
    """
    role: str
    content: str
    name: Optional[str] = None


@dataclass
class LLMResponse:
    """
    LLM 响应结果
    """
    success: bool
    content: str = ""
    total_tokens: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    error_message: str = ""
    error_type: Optional[LLMErrorType] = None
    is_mock: bool = False
    model: Optional[str] = None


# ========================================
# RAG 上下文解析器
# ========================================

class RAGContextParser:
    """
    RAG 上下文解析器

    用于从 System Prompt 中解析：
    1. 证据等级
    2. 检索到的片段数
    3. 参考资料内容
    4. 用户问题

    用于 Mock LLM 服务基于真实检索内容生成回答
    """

    # 正则表达式模式
    PATTERN_EVIDENCE_LEVEL = re.compile(r'证据等级[：:]\s*(\w+)')
    PATTERN_CHUNK_COUNT = re.compile(r'检索到片段数[：:]\s*(\d+)')
    PATTERN_SUFFICIENT = re.compile(r'证据充足[：:]\s*(\S+)')
    PATTERN_REASON = re.compile(r'原因[：:]\s*(.+)')

    # 参考资料解析模式
    # 匹配: [1] 文件: xxx.md 行: 10-30 相似度: 0.85
    PATTERN_REF_HEADER = re.compile(
        r'\[(\d+)\]\s*'
        r'(?:文件[：:]\s*([^\s]+(?:\s[^\s]+)*?)?\s*)?'
        r'(?:行[：:]\s*(\d+[-\s]?\d*)?\s*)?'
        r'(?:相似度[：:]\s*([\d.]+))?'
    )

    @classmethod
    def parse_system_prompt(cls, system_prompt: Optional[str]) -> ParsedRAGContext:
        """
        从 System Prompt 解析 RAG 上下文

        参数：
        - system_prompt: 完整的 System Prompt

        返回：
        - ParsedRAGContext: 解析后的上下文信息
        """
        default_context = ParsedRAGContext(
            question="",
            evidence_level="unknown",
            chunk_count=0,
            sufficient=False,
            reason=None,
            references=[],
            has_valid_references=False,
        )

        if not system_prompt:
            return default_context

        # 解析证据状态
        evidence_level = "unknown"
        chunk_count = 0
        sufficient = False
        reason = None

        match = cls.PATTERN_EVIDENCE_LEVEL.search(system_prompt)
        if match:
            evidence_level = match.group(1).strip()

        match = cls.PATTERN_CHUNK_COUNT.search(system_prompt)
        if match:
            try:
                chunk_count = int(match.group(1))
            except ValueError:
                chunk_count = 0

        match = cls.PATTERN_SUFFICIENT.search(system_prompt)
        if match:
            sufficient = match.group(1) == "是"

        match = cls.PATTERN_REASON.search(system_prompt)
        if match:
            reason = match.group(1).strip()

        # 解析参考资料
        references = cls._parse_references(system_prompt)
        has_valid_references = len(references) > 0 and evidence_level != "insufficient"

        return ParsedRAGContext(
            question="",
            evidence_level=evidence_level,
            chunk_count=chunk_count,
            sufficient=sufficient,
            reason=reason,
            references=references,
            has_valid_references=has_valid_references,
        )

    @classmethod
    def _parse_references(cls, system_prompt: str) -> List[ParsedReference]:
        """
        解析参考资料部分

        解析格式：
        [1] 文件: xxx.md 行: 10-30 相似度: 0.85
        内容:
        这里是文档内容...
        ------------------------------------------------------------
        """
        references: List[ParsedReference] = []

        # 查找 "## 参考资料" 部分
        ref_section_start = system_prompt.find("## 参考资料")
        if ref_section_start == -1:
            return references

        ref_section = system_prompt[ref_section_start:]

        # 按分隔符分割多个参考资料
        # 分隔符是 "------------------------------------------------------------" (60个-)
        ref_parts = re.split(r'-{60}', ref_section)

        for i, part in enumerate(ref_parts):
            part = part.strip()
            if not part:
                continue

            # 解析头部
            header_match = cls.PATTERN_REF_HEADER.search(part)
            if not header_match:
                continue

            ref_index = int(header_match.group(1)) if header_match.group(1) else (i + 1)
            file_name = header_match.group(2).strip() if header_match.group(2) else None
            line_range = header_match.group(3).strip() if header_match.group(3) else None
            similarity = float(header_match.group(4)) if header_match.group(4) else 0.0

            # 解析内容
            # 查找 "内容:" 之后的部分
            content_match = re.search(r'内容[：:]\s*(.+)', part, re.DOTALL)
            content = content_match.group(1).strip() if content_match else ""

            # 移除可能的后续头部标记
            content = re.split(r'\[\d+\]\s*文件', content)[0].strip()

            # 截断过长内容
            if len(content) > 500:
                content = content[:500] + "\n... [内容已截断]"

            ref = ParsedReference(
                index=ref_index,
                file_name=file_name,
                line_range=line_range,
                similarity=similarity,
                content=content,
            )
            references.append(ref)

        return references

    @classmethod
    def extract_question(cls, messages: List[LLMMessage]) -> str:
        """
        从消息列表中提取用户问题
        """
        for msg in reversed(messages):
            if msg.role == "user":
                # 移除额外的提示词
                question = re.sub(r'\n请基于提供的参考资料回答.*', '', msg.content, flags=re.DOTALL)
                return question.strip()
        return "未知问题"


class BaseLLMService(ABC):
    """
    LLM 服务基类
    """

    @abstractmethod
    async def chat(
        self,
        messages: List[LLMMessage],
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        """
        异步聊天接口

        参数：
        - messages: 对话消息列表
        - system_prompt: 系统提示（可选，将插入到消息列表开头）
        - temperature: 温度参数（0-1，越低越确定）
        - max_tokens: 最大生成 token 数
        - kwargs: 其他参数

        返回：
        - LLMResponse: 包含回答内容和 token 统计
        """
        pass

    @abstractmethod
    def chat_sync(
        self,
        messages: List[LLMMessage],
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        """
        同步聊天接口
        用于 BackgroundTasks
        """
        pass


class MockLLMService(BaseLLMService):
    """
    Mock LLM 服务

    改进版 Mock 服务：
    1. 解析真实的 RAG 上下文
    2. 基于检索到的真实内容生成有意义的回答
    3. 如果有检索内容，展示内容摘要
    4. 如果没有检索内容，返回资料不足的结构化回答
    """

    def __init__(self):
        logger.warning("使用 Mock LLM 服务 - 回答为模拟生成，不具备真实 AI 能力")
        logger.info("如需使用真实 LLM，请配置 LLM_API_KEY 环境变量")

    def _build_mock_response(
        self,
        messages: List[LLMMessage],
        system_prompt: Optional[str] = None
    ) -> str:
        """
        构建模拟回答

        改进版：
        1. 解析 System Prompt 中的 RAG 上下文
        2. 如果有检索内容，基于内容生成回答
        3. 如果没有检索内容，返回资料不足的回答
        """
        # 解析 RAG 上下文
        rag_context = RAGContextParser.parse_system_prompt(system_prompt)
        question = RAGContextParser.extract_question(messages)

        logger.debug(
            f"Mock LLM 解析上下文: "
            f"question='{question[:30]}...', "
            f"evidence_level={rag_context.evidence_level}, "
            f"references={len(rag_context.references)}"
        )

        # 根据证据等级和检索内容生成不同回答
        if rag_context.evidence_level == "insufficient" or not rag_context.has_valid_references:
            return self._build_insufficient_response(question, rag_context)
        else:
            return self._build_with_references_response(question, rag_context)

    def _build_with_references_response(
        self,
        question: str,
        rag_context: ParsedRAGContext
    ) -> str:
        """
        构建有检索内容的回答

        基于真实的检索内容生成有意义的回答，包括：
        - 展示检索到的文件列表
        - 展示关键内容片段
        - 保持结构化格式
        """
        # 构建已确认信息部分
        confirmed_info_parts = []
        for ref in rag_context.references[:3]:
            file_info = ref.file_name or "未知文件"
            if ref.line_range:
                file_info += f" (行: {ref.line_range})"

            # 提取内容的前 200 个字符作为摘要
            content_preview = ref.content[:200] if ref.content else "内容已截断"
            if len(ref.content) > 200:
                content_preview += "..."

            confirmed_info_parts.append(
                f"- 从文件「{file_info}」中检索到相关内容\n"
                f"  内容摘要：{content_preview}\n"
                f"  引用：[{ref.index}] {ref.file_name}"
            )

        # 构建合理推断部分
        inference_parts = []
        if rag_context.references:
            inference_parts.append(
                "- 检索到的片段与问题相关，可能包含答案所需的信息"
            )
            inference_parts.append(
                "- 真实大模型会基于这些片段的具体内容进行详细回答"
            )
            if len(rag_context.references) >= 2:
                inference_parts.append(
                    f"- 找到 {len(rag_context.references)} 个相关片段，信息较为全面"
                )

        # 构建引用摘要
        ref_summary_parts = []
        for ref in rag_context.references:
            ref_line = f"- [{ref.index}] {ref.file_name or '未知文件'}"
            if ref.line_range:
                ref_line += f" (行: {ref.line_range})"
            ref_line += f" [相似度: {ref.similarity:.2f}]"
            ref_summary_parts.append(ref_line)

        # 生成完整回答
        confirmed_info = "\n".join(confirmed_info_parts) if confirmed_info_parts else "- 暂无直接确认的信息"
        inferences = "\n".join(inference_parts) if inference_parts else "暂无"
        ref_summary = "\n".join(ref_summary_parts)

        return f"""## 结论摘要
您的问题「{question[:30]}...」已收到。系统已从知识库中检索到 {len(rag_context.references)} 个相关文档片段。以下是基于检索结果的模拟回答展示。

## 已确认信息
{confirmed_info}

## 合理推断
{inferences}

## 资料不足或不确定点
- 这是 Mock LLM 服务生成的模拟回答
- 真实环境中，大模型会基于检索到的具体内容进行详细回答
- 当前展示的是检索到的内容摘要，不是完整的 AI 回答

## 建议追问
1. 请配置 LLM_API_KEY 以获取真实 AI 回答
2. 尝试使用更具体的关键词提问
3. 如果回答不够详细，可以询问某个具体文件的内容

---
**检索到的参考资料摘要：**
{ref_summary}
"""

    def _build_insufficient_response(
        self,
        question: str,
        rag_context: ParsedRAGContext
    ) -> str:
        """
        构建资料不足的回答
        """
        reason = rag_context.reason or "未找到相关文档片段"

        return f"""## 结论摘要
当前资料不足以回答关于「{question[:30]}...」的问题。系统检测到知识库中缺少相关文档片段。

## 已确认信息
- 问题已接收并进行问题类型识别
- 已尝试执行向量检索：{reason}
- 证据等级：{rag_context.evidence_level}

## 合理推断
- 项目可能尚未上传相关文档资料
- 或已上传的文档尚未完成解析和索引
- 或问题涉及的主题在现有资料中未被覆盖

## 资料不足或不确定点
- 缺少相关文档资料，无法生成有依据的回答
- 无法确认问题涉及的具体项目细节
- 任何回答都可能是猜测而非基于事实

## 建议追问
1. 请先上传相关项目文档（需求文档、设计文档、代码说明等）
2. 确认文档已完成解析和索引（可检查文件状态）
3. 尝试使用更具体的关键词提问
4. 检查资料健康度报告，了解当前资料覆盖情况
"""

    async def chat(
        self,
        messages: List[LLMMessage],
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        """
        异步聊天接口（Mock 版本）
        """
        logger.info("Mock LLM 异步调用开始")
        content = self._build_mock_response(messages, system_prompt)

        # 模拟 token 消耗（约为字符数的 1/4）
        total_chars = len(content)
        estimated_tokens = max(1, total_chars // 4)

        logger.debug(f"Mock LLM 异步调用完成，生成 {len(content)} 字符")

        return LLMResponse(
            success=True,
            content=content,
            total_tokens=estimated_tokens,
            prompt_tokens=estimated_tokens // 2,
            completion_tokens=estimated_tokens // 2,
            is_mock=True,
            model="mock-llm"
        )

    def chat_sync(
        self,
        messages: List[LLMMessage],
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        """
        同步聊天接口（Mock 版本）
        """
        logger.info("Mock LLM 同步调用开始")
        content = self._build_mock_response(messages, system_prompt)

        total_chars = len(content)
        estimated_tokens = max(1, total_chars // 4)

        logger.debug(f"Mock LLM 同步调用完成，生成 {len(content)} 字符")

        return LLMResponse(
            success=True,
            content=content,
            total_tokens=estimated_tokens,
            prompt_tokens=estimated_tokens // 2,
            completion_tokens=estimated_tokens // 2,
            is_mock=True,
            model="mock-llm"
        )


class OpenAICompatibleLLMService(BaseLLMService):
    """
    OpenAI 兼容 LLM 服务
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
        self.model = model or settings.LLM_MODEL

        self._async_client: Optional[AsyncOpenAI] = None
        self._sync_client: Optional[OpenAI] = None

        logger.info(
            f"OpenAI 兼容 LLM 服务初始化: "
            f"model={self.model}, "
            f"base_url={self.base_url}"
        )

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

    def _build_messages(
        self,
        messages: List[LLMMessage],
        system_prompt: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        构建 API 消息格式
        """
        result = []

        # 添加系统提示
        if system_prompt:
            result.append({"role": "system", "content": system_prompt})

        # 添加对话消息
        for msg in messages:
            msg_dict = {"role": msg.role, "content": msg.content}
            if msg.name:
                msg_dict["name"] = msg.name
            result.append(msg_dict)

        return result

    async def chat(
        self,
        messages: List[LLMMessage],
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        """
        异步聊天接口
        """
        if not messages:
            return LLMResponse(
                success=False,
                error_message="消息列表不能为空",
                error_type=LLMErrorType.INPUT_INVALID
            )

        logger.info(
            f"OpenAI 异步 LLM 调用: "
            f"model={self.model}, "
            f"temperature={temperature}, "
            f"max_tokens={max_tokens}"
        )

        try:
            client = self._get_async_client()
            api_messages = self._build_messages(messages, system_prompt)

            response = await client.chat.completions.create(
                model=self.model,
                messages=api_messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )

            content = response.choices[0].message.content or ""

            logger.debug(
                f"OpenAI 异步 LLM 调用完成: "
                f"total_tokens={response.usage.total_tokens if response.usage else 0}"
            )

            return LLMResponse(
                success=True,
                content=content,
                total_tokens=response.usage.total_tokens if response.usage else 0,
                prompt_tokens=response.usage.prompt_tokens if response.usage else 0,
                completion_tokens=response.usage.completion_tokens if response.usage else 0,
                model=self.model
            )

        except Exception as e:
            error_type = LLMErrorType.API_ERROR
            error_msg = str(e)
            error_lower = error_msg.lower()

            if "api_key" in error_lower or "auth" in error_lower or "unauthorized" in error_lower:
                error_type = LLMErrorType.AUTH_FAILED
            elif "rate_limit" in error_lower or "rate limit" in error_lower or "429" in error_lower:
                error_type = LLMErrorType.RATE_LIMIT
            elif "openai" in error_lower and "import" in error_lower:
                error_type = LLMErrorType.SDK_MISSING

            logger.error(f"OpenAI 异步 LLM 调用失败: {error_msg}")

            return LLMResponse(
                success=False,
                error_message=f"LLM 调用失败: {error_msg}",
                error_type=error_type
            )

    def chat_sync(
        self,
        messages: List[LLMMessage],
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        """
        同步聊天接口
        """
        if not messages:
            return LLMResponse(
                success=False,
                error_message="消息列表不能为空",
                error_type=LLMErrorType.INPUT_INVALID
            )

        logger.info(
            f"OpenAI 同步 LLM 调用: "
            f"model={self.model}, "
            f"temperature={temperature}"
        )

        try:
            client = self._get_sync_client()
            api_messages = self._build_messages(messages, system_prompt)

            response = client.chat.completions.create(
                model=self.model,
                messages=api_messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )

            content = response.choices[0].message.content or ""

            logger.debug(
                f"OpenAI 同步 LLM 调用完成: "
                f"total_tokens={response.usage.total_tokens if response.usage else 0}"
            )

            return LLMResponse(
                success=True,
                content=content,
                total_tokens=response.usage.total_tokens if response.usage else 0,
                prompt_tokens=response.usage.prompt_tokens if response.usage else 0,
                completion_tokens=response.usage.completion_tokens if response.usage else 0,
                model=self.model
            )

        except Exception as e:
            error_type = LLMErrorType.API_ERROR
            error_msg = str(e)
            error_lower = error_msg.lower()

            if "api_key" in error_lower or "auth" in error_lower or "unauthorized" in error_lower:
                error_type = LLMErrorType.AUTH_FAILED
            elif "rate_limit" in error_lower or "rate limit" in error_lower or "429" in error_lower:
                error_type = LLMErrorType.RATE_LIMIT

            logger.error(f"OpenAI 同步 LLM 调用失败: {error_msg}")

            return LLMResponse(
                success=False,
                error_message=f"LLM 调用失败: {error_msg}",
                error_type=error_type
            )


class LLMServiceFactory:
    """
    LLM 服务工厂
    根据配置创建对应服务

    配置优先级：
    1. 未配置 LLM_API_KEY 或为空 → 使用 Mock 并警告
    2. 有有效配置 → 使用真实服务
    """

    _instance: Optional[BaseLLMService] = None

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

        api_key = settings.LLM_API_KEY
        if not api_key or api_key.strip() == '':
            issues.append('未配置 LLM_API_KEY 环境变量')

        placeholder_values = ['your-api-key', 'sk-xxx', 'placeholder', 'test', 'demo']
        if api_key and any(pv in api_key.lower() for pv in placeholder_values):
            issues.append(f'LLM_API_KEY 看起来是占位符: {api_key[:10]}...')

        base_url = settings.LLM_BASE_URL
        if not base_url or base_url.strip() == '':
            issues.append('未配置 LLM_BASE_URL 环境变量')

        model = settings.LLM_MODEL
        if not model or model.strip() == '':
            issues.append('未配置 LLM_MODEL 环境变量')

        if issues:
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
    def get_instance(cls) -> BaseLLMService:
        """
        获取单例实例

        配置验证逻辑：
        1. 配置不完整 → 使用 Mock 并打印警告
        2. 配置完整 → 使用真实 OpenAI 兼容服务
        """
        if cls._instance is None:
            settings = get_settings()
            config_status = cls._validate_config()

            if config_status['use_mock']:
                if config_status['issues']:
                    logger.warning("=" * 60)
                    logger.warning("[LLM 配置警告]")
                    for issue in config_status['issues']:
                        logger.warning(f"  - {issue}")
                    logger.warning("\n当前使用 Mock LLM 服务。")
                    logger.warning("Mock 服务特点：")
                    logger.warning("  - 解析真实检索内容生成模拟回答")
                    logger.warning("  - 不调用真实大模型 API")
                    logger.warning("  - 不消耗 Token")
                    logger.warning("\n如需使用真实 LLM 服务，请配置：")
                    logger.warning("  1. LLM_API_KEY - 您的 API 密钥")
                    logger.warning("  2. LLM_BASE_URL - API 基础 URL")
                    logger.warning("  3. LLM_MODEL - 聊天模型名称")
                    logger.warning("=" * 60)

                cls._instance = MockLLMService()
            else:
                cls._instance = OpenAICompatibleLLMService()

        return cls._instance

    @classmethod
    def force_mock(cls) -> BaseLLMService:
        """
        强制使用 Mock 服务（用于测试）
        """
        cls._instance = MockLLMService()
        return cls._instance

    @classmethod
    def reset(cls):
        """
        重置实例（用于测试）
        """
        cls._instance = None


def create_llm_service() -> BaseLLMService:
    return LLMServiceFactory.get_instance()
