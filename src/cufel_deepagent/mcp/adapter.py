"""
MCP 工具适配器

将异步 MCP 工具适配为同步工具，以便与现有的工具调用系统兼容
"""

import asyncio
from typing import Any
from langchain_core.tools import StructuredTool


class MCPToolsAdapter:
    """MCP 工具适配器

    将异步的 MCP 工具包装成同步工具，确保与现有系统兼容
    """

    def __init__(self, mcp_tools: list[Any]) -> None:
        """初始化适配器

        Args:
            mcp_tools: 异步 MCP 工具列表
        """
        self.mcp_tools: list[Any] = mcp_tools
        self.sync_tools_cache: list[StructuredTool] | None = None

    def get_sync_tools(self) -> list[StructuredTool]:
        """获取同步化的 MCP 工具列表"""
        if self.sync_tools_cache is None:
            self.sync_tools_cache = []
            for async_tool in self.mcp_tools:
                sync_tool = self._convert_to_sync_tool(async_tool)
                if sync_tool:
                    self.sync_tools_cache.append(sync_tool)
        return self.sync_tools_cache

    def _convert_to_sync_tool(self, async_tool: Any) -> StructuredTool | None:
        """将异步 MCP 工具转换为同步工具

        Args:
            async_tool: 异步 MCP 工具

        Returns:
            同步化的工具
        """
        if not hasattr(async_tool, "ainvoke"):
            # 如果工具不支持异步，直接返回
            return async_tool

        # 创建同步包装函数
        def sync_wrapper(**kwargs: Any) -> Any:
            """同步包装函数"""
            try:
                # 获取或创建事件循环
                try:
                    loop = asyncio.get_event_loop()
                except RuntimeError:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)

                return loop.run_until_complete(async_tool.ainvoke(kwargs))
            except Exception as e:
                # 捕获所有异常详情
                import traceback
                tb_str = traceback.format_exc()
                error_msg = str(e) or f"Exception type: {type(e).__name__}"
                error_detail = f"{error_msg}\n{tb_str}" if tb_str.strip() != "NoneType: None\n" else error_msg

                # 如果有嵌套循环问题，尝试创建新的循环
                try:
                    new_loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(new_loop)
                    result = new_loop.run_until_complete(async_tool.ainvoke(kwargs))
                    new_loop.close()
                    return result
                except Exception as inner_e:
                    import traceback as tb
                    inner_tb = tb.format_exc()
                    inner_msg = str(inner_e) or f"Exception type: {type(inner_e).__name__}"
                    inner_detail = f"{inner_msg}\n{inner_tb}" if inner_tb.strip() != "NoneType: None\n" else inner_msg
                    return f"Error: Failed to execute MCP tool {async_tool.name}: {inner_detail}"

        # 返回包装后的工具
        sync_tool = StructuredTool(
            args_schema=async_tool.args_schema,
            description=async_tool.description,
            name=async_tool.name,
            func=sync_wrapper,
        )

        return sync_tool

    def clear_cache(self) -> None:
        """清空同步工具缓存"""
        self.sync_tools_cache = None


# 全局适配器实例
_mcp_adapter: MCPToolsAdapter | None = None


def get_sync_mcp_tools(mcp_tools: list[Any]) -> list[StructuredTool]:
    """获取同步化的 MCP 工具列表

    Args:
        mcp_tools: 异步 MCP 工具列表

    Returns:
        同步化的工具列表
    """
    global _mcp_adapter
    if _mcp_adapter is None or _mcp_adapter.mcp_tools != mcp_tools:
        _mcp_adapter = MCPToolsAdapter(mcp_tools)
    return _mcp_adapter.get_sync_tools()


def clear_mcp_adapter_cache() -> None:
    """清空 MCP 适配器缓存"""
    global _mcp_adapter
    if _mcp_adapter:
        _mcp_adapter.clear_cache()
