"""
MCP 拦截器工具

提供 MCP 工具调用的拦截器，包括认证、错误处理和重试逻辑
"""

import asyncio
import logging
from typing import Any

from langchain_mcp_adapters.interceptors import MCPToolCallRequest

# 配置日志
logger = logging.getLogger(__name__)


async def auth_and_error_interceptor(request: MCPToolCallRequest, handler: Any) -> str:
    """认证和错误处理拦截器

    功能：
    1. 添加认证头
    2. 实现重试逻辑（指数退避）
    3. 错误处理和日志记录

    Args:
        request: 工具调用请求
        handler: 处理器函数

    Returns:
        工具执行结果或错误消息
    """
    # 1. 动态添加认证头（如果需要）
    headers = request.headers or {}
    # 注意：runtime 访问可能需要在实际使用时配置
    # 这里可以后续添加从配置或环境变量获取认证信息

    # 2. 重试逻辑（指数退避）
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            modified_request = request.override(headers=headers)
            result = await handler(modified_request)
            logger.debug(f"Tool {request.name} executed successfully")
            return result
        except Exception as e:
            last_error = e
            if attempt == 2:
                # 最后一次尝试失败
                logger.error(f"Tool {request.name} failed after 3 attempts: {e}")
                return f"Error: MCP tool execution failed - {str(e)}"
            # 等待时间：0.5s, 1s, 2s
            wait_time = 0.5 * (2**attempt)
            logger.warning(
                f"Tool {request.name} failed (attempt {attempt + 1}), retrying in {wait_time}s: {e}"
            )
            await asyncio.sleep(wait_time)

    # 如果到达这里，说明所有重试都失败了
    return f"Error: Tool execution failed after retries - {str(last_error)}"


async def progress_callback(
    progress: float, total: float | None, message: str | None, context: Any
) -> None:
    """进度回调处理器

    Args:
        progress: 当前进度
        total: 总进度
        message: 进度消息
        context: 上下文信息
    """
    # 进度回调在工具执行期间频繁调用，使用 DEBUG 级别避免干扰主流程
    if total:
        percent = (progress / total) * 100
        logger.debug(f"[{context.server_name}] Progress: {percent:.1f}% - {message}")
    else:
        logger.debug(f"[{context.server_name}] Progress: {progress:.0f}% - {message}")
