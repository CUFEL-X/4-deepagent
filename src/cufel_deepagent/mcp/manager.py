"""
MCP 工具管理器

提供现代化的 MCP 客户端管理和工具获取功能
- 支持状态化会话
- 支持拦截器（认证、错误处理、重试）
- 支持进度回调和日志
- 智能缓存机制
- 配置即用，无需包装器

参考 Claude Code 的简洁设计理念
"""

import asyncio
import logging
import sys
import time
from dataclasses import dataclass, field
from typing import Any

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools
from langchain_mcp_adapters.callbacks import Callbacks

from cufel_deepagent.mcp.interceptors import (
    auth_and_error_interceptor,
    progress_callback,
)
from cufel_deepagent.mcp.mcp import MCP_SERVERS_CONFIG

# 尝试导入 exceptiongroup 处理
try:
    from exceptiongroup import BaseExceptionGroup
    HAS_EXCEPTIONGROUP = True
except ImportError:
    HAS_EXCEPTIONGROUP = False
    # 如果没有 exceptiongroup，定义一个简单的处理函数
    def flatten_exceptions(exc):
        """将异常展平为列表"""
        if isinstance(exc, (Exception, BaseException)):
            return [exc]
        return []

# from cufel_deepagent.mcp.mcp_logger import setup_mcp_logger

# 配置日志
logger = logging.getLogger(__name__)


# # 设置 MCP 专用日志处理器
# setup_mcp_logger()


# =============================================================================
# 数据类定义
# =============================================================================

@dataclass
class MCPResourceInfo:
    """MCP 资源信息（仅元数据，不含内容）"""
    uri: str
    name: str
    description: str


@dataclass
class MCPPromptInfo:
    """MCP 提示词信息"""
    name: str
    description: str
    arguments: list[dict] = field(default_factory=list)
    # Prompt 的内容将直接写入系统提示词
    content: str = ""


class MCPToolsManager:
    """现代化 MCP 工具管理器

    特性：
    - 单例模式客户端
    - 智能缓存（TTL）
    - 状态化会话支持
    - 拦截器系统（认证、错误处理、重试）
    - 进度和日志回调
    - 直接暴露工具，无需包装器
    """

    def __init__(self, cache_ttl: int = 300) -> None:
        """初始化 MCP 工具管理器

        Args:
            cache_ttl: 缓存生存时间（秒），默认 5 分钟
        """
        self._client: Any | None = None
        self._tools_cache: dict[str, Any] = {}
        self._cache_ttl: int = cache_ttl

    async def _get_client(self) -> MultiServerMCPClient:
        """获取 MCP 客户端（单例模式）"""
        if self._client is None:
            # 创建客户端，启用工具名前缀（自动添加 server_ 前缀）
            self._client = MultiServerMCPClient(
                MCP_SERVERS_CONFIG,
                tool_interceptors=[auth_and_error_interceptor],
                callbacks=Callbacks(on_progress=progress_callback),
                tool_name_prefix=True,  # 工具名格式: "server_toolname"
            )
            logger.info("MCP client 初始化中")

        return self._client

    async def get_tools(self, server_name: str | None = None) -> list[Any]:
        """获取 MCP 工具

        Args:
            server_name: 可选，指定服务器名称（如 "fetch", "yfinance"）

        Returns:
            工具列表
        """
        cache_key = server_name or "all"

        # 检查缓存
        if cache_key in self._tools_cache:
            tools, timestamp = self._tools_cache[cache_key]
            if time.time() - timestamp < self._cache_ttl:
                logger.debug(f"Returning cached tools for {cache_key}")
                return tools

        # 获取客户端
        client = await self._get_client()

        if server_name:
            # 使用状态化会话（推荐）
            logger.info(f"从 {server_name} 服务器加载 Tools ... ")
            async with client.session(server_name) as session:
                tools = await load_mcp_tools(session)
        else:
            # 获取所有工具
            logger.info("从 MCP server 中加载 Tools ...")
            tools = await client.get_tools()

        # 缓存结果
        self._tools_cache[cache_key] = (tools, time.time())
        logger.info(f"已解析 {len(tools)} 个 Tools  {cache_key}")

        return tools

    async def get_tools_dict(self) -> dict[str, Any]:
        """获取所有工具的字典格式（用于直接传递给 Agent）

        Returns:
            {工具名: 工具对象} 的字典
        """
        all_tools = await self.get_tools()
        return {tool.name: tool for tool in all_tools}

    async def get_server_tools(self, server_name: str) -> dict[str, Any]:
        """获取指定服务器的工具字典

        Args:
            server_name: 服务器名称

        Returns:
            {工具名: 工具对象} 的字典
        """
        tools = await self.get_tools(server_name)
        return {tool.name: tool for tool in tools}

    async def close(self) -> None:
        """关闭所有连接"""
        if self._client:
            # MultiServerMCPClient 可能没有 close 方法，只重置状态
            self._client = None
            self._tools_cache.clear()
            # logger.info("MCP client closed")

    async def clear_cache(self) -> None:
        """清空工具缓存"""
        self._tools_cache.clear()
        logger.info("MCP tools cache cleared")

    def get_cache_info(self) -> dict[str, Any]:
        """获取缓存信息

        Returns:
            缓存状态信息
        """
        info = {
            "cache_size": len(self._tools_cache),
            "cache_ttl": self._cache_ttl,
            "cached_servers": list(self._tools_cache.keys()),
            "cache_entries": {},
        }

        for key, (tools, timestamp) in self._tools_cache.items():
            age = time.time() - timestamp
            info["cache_entries"][key] = {
                "tools_count": len(tools),
                "age_seconds": round(age, 2),
                "fresh": age < self._cache_ttl,
            }

        return info

    # =============================================================================
    # Resources 和 Prompts 获取方法
    # =============================================================================

    async def get_resources_info(self, server_name: str | None = None) -> list[MCPResourceInfo]:
        """获取 MCP 资源信息（仅元数据，不含内容）

        Args:
            server_name: 可选，指定服务器名称

        Returns:
            资源信息列表
        """
        cache_key = f"resources:{server_name or 'all'}"

        # 检查缓存
        if cache_key in self._tools_cache:
            resources, timestamp = self._tools_cache[cache_key]
            if time.time() - timestamp < self._cache_ttl:
                logger.debug(f"Returning cached resources for {cache_key}")
                return resources

        client = await self._get_client()
        resources: list[MCPResourceInfo] = []

        def log_exception(name: str, exc: BaseException):
            """记录异常信息（区分业务错误和真正异常）"""
            # 业务预期错误（服务器不支持的功能、连接问题）
            business_errors = [
                "Method not found",
                "URL is required",
                "not implemented",
                "unhandled errors in a TaskGroup",  # MCP 服务器连接问题
                "ExceptionGroup",  # 嵌套异常通常是连接问题
            ]
            is_business_error = any(err in str(exc) for err in business_errors)

            if HAS_EXCEPTIONGROUP and isinstance(exc, BaseExceptionGroup):
                for e in exc.exceptions:
                    if is_business_error or any(err in str(e) for err in business_errors):
                        logger.debug(f"[MCP] {name}: {type(e).__name__} - {e}")
                    else:
                        logger.warning(f"[MCP] Failed {name}: {type(e).__name__} - {e}")
            else:
                if is_business_error:
                    logger.debug(f"[MCP] {name}: {type(exc).__name__} - {exc}")
                else:
                    logger.warning(f"[MCP] Failed {name}: {type(exc).__name__} - {exc}")

        if server_name:
            # 获取指定服务器的资源
            try:
                resource_blobs = await client.get_resources(server_name)
                for blob in resource_blobs:
                    resources.append(MCPResourceInfo(
                        uri=blob.metadata.get("uri", ""),
                        name=blob.metadata.get("name", ""),
                        description=blob.metadata.get("description", f"来自 {server_name} 服务器的资源"),
                    ))
            except BaseException as e:
                log_exception(server_name, e)
        else:
            # 获取所有服务器的资源
            server_names = list(MCP_SERVERS_CONFIG.keys())
            for name in server_names:
                try:
                    resource_blobs = await client.get_resources(name)
                    for blob in resource_blobs:
                        resources.append(MCPResourceInfo(
                            uri=blob.metadata.get("uri", ""),
                            name=blob.metadata.get("name", ""),
                            description=blob.metadata.get("description", f"来自 {name} 服务器"),
                        ))
                except BaseException as e:
                    log_exception(name, e)

        # 缓存结果
        self._tools_cache[cache_key] = (resources, time.time())
        logger.info(f"已解析 {len(resources)} 个 Resources  {cache_key}")

        return resources

    async def get_prompts_info(self, server_name: str | None = None) -> list[MCPPromptInfo]:
        """获取 MCP 提示词信息（包括内容和描述）

        Args:
            server_name: 可选，指定服务器名称

        Returns:
            提示词信息列表
        """
        cache_key = f"prompts:{server_name or 'all'}"

        # 检查缓存
        if cache_key in self._tools_cache:
            prompts, timestamp = self._tools_cache[cache_key]
            if time.time() - timestamp < self._cache_ttl:
                logger.debug(f"Returning cached prompts for {cache_key}")
                return prompts

        client = await self._get_client()
        prompts: list[MCPPromptInfo] = []

        def log_exception(name: str, exc: BaseException):
            """记录异常信息（区分业务错误和真正异常）"""
            # 业务预期错误（服务器不支持的功能、连接问题）
            business_errors = [
                "Method not found",
                "URL is required",
                "not implemented",
                "unhandled errors in a TaskGroup",  # MCP 服务器连接问题
                "ExceptionGroup",  # 嵌套异常通常是连接问题
            ]
            is_business_error = any(err in str(exc) for err in business_errors)

            if HAS_EXCEPTIONGROUP and isinstance(exc, BaseExceptionGroup):
                for e in exc.exceptions:
                    if is_business_error or any(err in str(e) for err in business_errors):
                        logger.debug(f"[MCP] {name}: {type(e).__name__} - {e}")
                    else:
                        logger.warning(f"[MCP] Failed {name}: {type(e).__name__} - {e}")
            else:
                if is_business_error:
                    logger.debug(f"[MCP] {name}: {type(exc).__name__} - {exc}")
                else:
                    logger.warning(f"[MCP] Failed {name}: {type(exc).__name__} - {exc}")

        if server_name:
            # 获取指定服务器的提示词
            try:
                async with client.session(server_name) as session:
                    # 直接获取提示词内容
                    messages = await session.get_prompt("instruction_manual")
                    content_parts = []
                    for msg in messages:
                        if hasattr(msg, "content") and isinstance(msg.content, str):
                            content_parts.append(msg.content)
                        elif hasattr(msg, "content"):
                            content_parts.append(str(msg.content))
                    content = "\n".join(content_parts)

                    prompts.append(MCPPromptInfo(
                        name="instruction_manual",
                        description="金融教学助手提示词",
                        arguments=[],
                        content=content,
                    ))
            except BaseException as e:
                log_exception(f"get prompt for {server_name}", e)
        else:
            # 获取所有服务器的提示词
            server_names = list(MCP_SERVERS_CONFIG.keys())
            for name in server_names:
                try:
                    async with client.session(name) as session:
                        # 尝试获取已知的提示词
                        for prompt_name in ["instruction_manual"]:
                            try:
                                result = await session.get_prompt(prompt_name)
                                # GetPromptResult 有一个 messages 属性
                                content_parts = []
                                if hasattr(result, 'messages'):
                                    messages = result.messages
                                else:
                                    messages = [result]  # 兼容旧格式
                                for msg in messages:
                                    if hasattr(msg, "content"):
                                        # content 可能是 TextContent 对象，需要提取 .text 属性
                                        if hasattr(msg.content, 'text'):
                                            content_parts.append(msg.content.text)
                                        elif isinstance(msg.content, str):
                                            content_parts.append(msg.content)
                                        else:
                                            content_parts.append(str(msg.content))
                                content = "\n".join(content_parts)

                                prompts.append(MCPPromptInfo(
                                    name=f"{name}:{prompt_name}",
                                    description=f"{name} 的使用指南",
                                    arguments=[],
                                    content=content,
                                ))
                            except BaseException as e:
                                log_exception(f"get prompt {prompt_name} for {name}", e)
                except BaseException as e:
                    log_exception(f"session for {name}", e)

        # 缓存结果
        self._tools_cache[cache_key] = (prompts, time.time())
        logger.info(f"已解析 {len(prompts)} 个 Prompts  {cache_key}")

        return prompts


# 全局单例实例
_mcp_manager = MCPToolsManager()


# =============================================================================
# 便捷函数（保持向后兼容）
# =============================================================================


def _get_mcp_tools_sync() -> list[Any]:
    """同步获取所有 MCP 工具（向后兼容）"""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    if loop.is_running():
        # 如果事件循环正在运行，使用 future
        future = asyncio.ensure_future(_mcp_manager.get_tools())
        return loop.run_until_complete(future)
    else:
        return loop.run_until_complete(_mcp_manager.get_tools())


async def _get_mcp_tools_async() -> list[Any]:
    """异步获取所有 MCP 工具"""
    return await _mcp_manager.get_tools()


async def _get_mcp_tools_dict_async() -> dict[str, Any]:
    """异步获取 MCP 工具字典"""
    return await _mcp_manager.get_tools_dict()


def _close_mcp_sync() -> None:
    """同步关闭 MCP 连接（向后兼容）"""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            future = asyncio.ensure_future(_mcp_manager.close())
            loop.run_until_complete(future)
        else:
            loop.run_until_complete(_mcp_manager.close())
    except RuntimeError:
        pass


# =============================================================================
# Resources 和 Prompts 便捷函数
# =============================================================================

def _get_mcp_resources_info_sync() -> list[MCPResourceInfo]:
    """同步获取 MCP 资源信息（向后兼容）"""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    if loop.is_running():
        future = asyncio.ensure_future(_mcp_manager.get_resources_info())
        return loop.run_until_complete(future)
    else:
        return loop.run_until_complete(_mcp_manager.get_resources_info())


def _get_mcp_prompts_info_sync() -> list[MCPPromptInfo]:
    """同步获取 MCP 提示词信息（向后兼容）"""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    if loop.is_running():
        future = asyncio.ensure_future(_mcp_manager.get_prompts_info())
        return loop.run_until_complete(future)
    else:
        return loop.run_until_complete(_mcp_manager.get_prompts_info())


async def _get_mcp_resources_info_async() -> list[MCPResourceInfo]:
    """异步获取 MCP 资源信息"""
    return await _mcp_manager.get_resources_info()


async def _get_mcp_prompts_info_async() -> list[MCPPromptInfo]:
    """异步获取 MCP 提示词信息"""
    return await _mcp_manager.get_prompts_info()


# =============================================================================
# 导出接口
# =============================================================================

__all__ = [
    "MCPToolsManager",
    "MCP_SERVERS_CONFIG",
    "_mcp_manager",
    "_get_mcp_tools_sync",
    "_get_mcp_tools_async",
    "_get_mcp_tools_dict_async",
    "_close_mcp_sync",
    # Resources 和 Prompts
    "MCPResourceInfo",
    "MCPPromptInfo",
    "_get_mcp_resources_info_sync",
    "_get_mcp_prompts_info_sync",
    "_get_mcp_resources_info_async",
    "_get_mcp_prompts_info_async",
]
