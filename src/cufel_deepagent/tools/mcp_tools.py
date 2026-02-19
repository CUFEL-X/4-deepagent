"""
MCP 工具获取和管理

直接从 MCP 管理器获取工具，支持自动适配和缓存
"""

from typing import Any

# 全局配置加载
from dotenv import load_dotenv

load_dotenv()


class _MCPToolsDynamicList:
    """动态 MCP 工具列表，直接从 MCP 管理器获取工具

    特性：
    - 无需手动维护工具列表
    - 自动发现和加载 MCP 工具
    - 缓存机制提高性能
    - 支持状态化会话
    - 自动适配异步 MCP 工具为同步调用
    """

    def __init__(self) -> None:
        self._cached_async_tools: Any = None
        self._cached_sync_tools: Any = None

    async def _collect_async(self) -> list[Any]:
        """收集所有 MCP 工具（异步原始）"""
        if self._cached_async_tools is None:
            try:
                # 延迟导入避免循环依赖
                from cufel_deepagent.mcp.manager import _mcp_manager

                # 使用原始方法获取所有工具（已带 server_ 前缀）
                self._cached_async_tools = await _mcp_manager.get_tools()
            except Exception as e:
                print(f"Warning: Failed to load MCP tools: {e}")
                self._cached_async_tools = []
        return self._cached_async_tools

    def _collect_sync(self) -> list[Any]:
        """同步收集并适配 MCP 工具"""
        if self._cached_sync_tools is None:
            try:
                # 使用异步收集方法（共享同一个收集逻辑）
                import asyncio
                try:
                    loop = asyncio.get_event_loop()
                except RuntimeError:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)

                # 获取带 server_name 的异步工具
                async_tools = loop.run_until_complete(self._collect_async())

                # 使用适配器转换为同步工具
                from cufel_deepagent.mcp.adapter import get_sync_mcp_tools
                self._cached_sync_tools = get_sync_mcp_tools(async_tools)
            except Exception as e:
                print(f"Warning: Failed to load MCP tools: {e}")
                self._cached_sync_tools = []

        return self._cached_sync_tools

    def __iter__(self) -> object:
        """支持迭代"""
        return iter(self._collect_sync())

    def __len__(self) -> int:
        """支持 len()"""
        return len(self._collect_sync())

    def __getitem__(self, index: int) -> Any:
        """支持索引访问"""
        return self._collect_sync()[index]

    def __repr__(self) -> str:
        """支持 repr()"""
        return repr(self._collect_sync())

    def clear_cache(self) -> None:
        """清空缓存"""
        self._cached_async_tools = None
        self._cached_sync_tools = None


# 实例化动态 MCP 工具列表
MCP_TOOLS = _MCPToolsDynamicList()


def get_mcp_tools() -> list[Any]:
    """获取 MCP 工具列表"""
    return list(MCP_TOOLS)


def clear_mcp_tools_cache() -> None:
    """清空 MCP 工具缓存"""
    MCP_TOOLS.clear_cache()
