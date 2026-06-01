# ========================================
# Project Insight Copilot v0.2
# 重试机制工具类
# ========================================
# 实现指数退避重试机制
# 支持同步和异步函数
# ========================================

import asyncio
import logging
import time
from functools import wraps
from typing import Callable, Any, Type, Tuple, List, Optional, Union
from dataclasses import dataclass

from app.config import get_settings

logger = logging.getLogger(__name__)


# ========================================
# 重试配置数据类
# ========================================

@dataclass
class RetryConfig:
    """
    重试配置数据类
    """
    max_retries: int = 3
    initial_wait: float = 1.0
    max_wait: float = 10.0
    backoff_factor: float = 2.0
    retry_exceptions: Tuple[Type[Exception], ...] = (Exception,)
    retry_status_codes: Optional[List[int]] = None

    @classmethod
    def from_settings(cls) -> "RetryConfig":
        """
        从配置文件创建重试配置
        """
        settings = get_settings()
        return cls(
            max_retries=settings.API_MAX_RETRIES,
            initial_wait=settings.API_RETRY_INITIAL_WAIT,
            max_wait=settings.API_RETRY_MAX_WAIT,
            retry_status_codes=settings.API_RETRY_STATUS_CODES,
        )


# ========================================
# 同步重试装饰器
# ========================================

def retry_sync(
    max_retries: int = None,
    initial_wait: float = None,
    max_wait: float = None,
    backoff_factor: float = 2.0,
    retry_exceptions: Tuple[Type[Exception], ...] = (Exception,),
    retry_status_codes: List[int] = None,
):
    """
    同步函数重试装饰器

    使用指数退避策略进行重试

    参数：
    - max_retries: 最大重试次数
    - initial_wait: 初始等待时间（秒）
    - max_wait: 最大等待时间（秒）
    - backoff_factor: 退避因子
    - retry_exceptions: 需要重试的异常类型
    - retry_status_codes: 需要重试的 HTTP 状态码（可选）

    示例：
        @retry_sync(max_retries=3, initial_wait=1.0)
        def call_api():
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            settings = get_settings()
            actual_max_retries = max_retries if max_retries is not None else settings.API_MAX_RETRIES
            actual_initial_wait = initial_wait if initial_wait is not None else settings.API_RETRY_INITIAL_WAIT
            actual_max_wait = max_wait if max_wait is not None else settings.API_RETRY_MAX_WAIT
            actual_status_codes = retry_status_codes if retry_status_codes is not None else settings.API_RETRY_STATUS_CODES

            last_exception: Optional[Exception] = None

            for attempt in range(actual_max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except retry_exceptions as e:
                    last_exception = e

                    # 如果是最后一次尝试，不等待，直接抛出
                    if attempt >= actual_max_retries:
                        logger.warning(
                            f"函数 {func.__name__} 重试 {actual_max_retries} 次后仍失败: {e}"
                        )
                        raise

                    # 计算等待时间（指数退避）
                    wait_time = min(
                        actual_initial_wait * (backoff_factor ** attempt),
                        actual_max_wait
                    )

                    logger.info(
                        f"函数 {func.__name__} 第 {attempt + 1} 次调用失败: {e}，"
                        f"{wait_time:.2f} 秒后重试（剩余 {actual_max_retries - attempt} 次）"
                    )

                    time.sleep(wait_time)

            # 理论上不会执行到这里
            if last_exception:
                raise last_exception
            return None

        return wrapper
    return decorator


# ========================================
# 异步重试装饰器
# ========================================

def retry_async(
    max_retries: int = None,
    initial_wait: float = None,
    max_wait: float = None,
    backoff_factor: float = 2.0,
    retry_exceptions: Tuple[Type[Exception], ...] = (Exception,),
    retry_status_codes: List[int] = None,
):
    """
    异步函数重试装饰器

    使用指数退避策略进行重试

    参数：
    - max_retries: 最大重试次数
    - initial_wait: 初始等待时间（秒）
    - max_wait: 最大等待时间（秒）
    - backoff_factor: 退避因子
    - retry_exceptions: 需要重试的异常类型
    - retry_status_codes: 需要重试的 HTTP 状态码（可选）

    示例：
        @retry_async(max_retries=3, initial_wait=1.0)
        async def call_api():
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            settings = get_settings()
            actual_max_retries = max_retries if max_retries is not None else settings.API_MAX_RETRIES
            actual_initial_wait = initial_wait if initial_wait is not None else settings.API_RETRY_INITIAL_WAIT
            actual_max_wait = max_wait if max_wait is not None else settings.API_RETRY_MAX_WAIT

            last_exception: Optional[Exception] = None

            for attempt in range(actual_max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except retry_exceptions as e:
                    last_exception = e

                    # 如果是最后一次尝试，不等待，直接抛出
                    if attempt >= actual_max_retries:
                        logger.warning(
                            f"函数 {func.__name__} 重试 {actual_max_retries} 次后仍失败: {e}"
                        )
                        raise

                    # 计算等待时间（指数退避）
                    wait_time = min(
                        actual_initial_wait * (backoff_factor ** attempt),
                        actual_max_wait
                    )

                    logger.info(
                        f"函数 {func.__name__} 第 {attempt + 1} 次调用失败: {e}，"
                        f"{wait_time:.2f} 秒后重试（剩余 {actual_max_retries - attempt} 次）"
                    )

                    await asyncio.sleep(wait_time)

            # 理论上不会执行到这里
            if last_exception:
                raise last_exception
            return None

        return wrapper
    return decorator


# ========================================
# 便捷函数：带重试的同步执行
# ========================================

def execute_with_retry_sync(
    func: Callable,
    *args,
    max_retries: int = None,
    initial_wait: float = None,
    max_wait: float = None,
    retry_exceptions: Tuple[Type[Exception], ...] = (Exception,),
    **kwargs,
) -> Any:
    """
    带重试的同步函数执行

    参数：
    - func: 要执行的函数
    - args: 函数位置参数
    - max_retries: 最大重试次数
    - initial_wait: 初始等待时间
    - max_wait: 最大等待时间
    - retry_exceptions: 需要重试的异常类型
    - kwargs: 函数字典参数

    返回：
    - 函数执行结果
    """
    settings = get_settings()
    actual_max_retries = max_retries if max_retries is not None else settings.API_MAX_RETRIES
    actual_initial_wait = initial_wait if initial_wait is not None else settings.API_RETRY_INITIAL_WAIT
    actual_max_wait = max_wait if max_wait is not None else settings.API_RETRY_MAX_WAIT

    last_exception: Optional[Exception] = None

    for attempt in range(actual_max_retries + 1):
        try:
            return func(*args, **kwargs)
        except retry_exceptions as e:
            last_exception = e

            if attempt >= actual_max_retries:
                logger.warning(f"执行重试 {actual_max_retries} 次后仍失败: {e}")
                raise

            wait_time = min(actual_initial_wait * (2 ** attempt), actual_max_wait)
            logger.info(f"第 {attempt + 1} 次执行失败: {e}，{wait_time:.2f} 秒后重试")
            time.sleep(wait_time)

    if last_exception:
        raise last_exception
    return None


# ========================================
# 便捷函数：带重试的异步执行
# ========================================

async def execute_with_retry_async(
    func: Callable,
    *args,
    max_retries: int = None,
    initial_wait: float = None,
    max_wait: float = None,
    retry_exceptions: Tuple[Type[Exception], ...] = (Exception,),
    **kwargs,
) -> Any:
    """
    带重试的异步函数执行

    参数：
    - func: 要执行的异步函数
    - args: 函数位置参数
    - max_retries: 最大重试次数
    - initial_wait: 初始等待时间
    - max_wait: 最大等待时间
    - retry_exceptions: 需要重试的异常类型
    - kwargs: 函数字典参数

    返回：
    - 函数执行结果
    """
    settings = get_settings()
    actual_max_retries = max_retries if max_retries is not None else settings.API_MAX_RETRIES
    actual_initial_wait = initial_wait if initial_wait is not None else settings.API_RETRY_INITIAL_WAIT
    actual_max_wait = max_wait if max_wait is not None else settings.API_RETRY_MAX_WAIT

    last_exception: Optional[Exception] = None

    for attempt in range(actual_max_retries + 1):
        try:
            return await func(*args, **kwargs)
        except retry_exceptions as e:
            last_exception = e

            if attempt >= actual_max_retries:
                logger.warning(f"执行重试 {actual_max_retries} 次后仍失败: {e}")
                raise

            wait_time = min(actual_initial_wait * (2 ** attempt), actual_max_wait)
            logger.info(f"第 {attempt + 1} 次执行失败: {e}，{wait_time:.2f} 秒后重试")
            await asyncio.sleep(wait_time)

    if last_exception:
        raise last_exception
    return None


# ========================================
# 创建 utils 包的 __init__.py
# ========================================
# 注意：需要确保 app/utils 目录存在 __init__.py
