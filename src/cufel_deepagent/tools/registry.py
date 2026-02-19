"""
工具注册表和动态收集机制

负责：
1. 自动发现和收集所有原生工具
2. 提供动态列表和管理功能
"""

from typing import Any
from functools import lru_cache


def _is_tool(obj: Any) -> bool:
    """检查对象是否是工具"""
    return (
        hasattr(obj, "name")
        and hasattr(obj, "description")
        and type(obj).__name__ == "StructuredTool"
    )


@lru_cache(maxsize=1)
def _get_cached_native_tools() -> tuple[Any, ...]:
    """获取所有原生工具（带缓存）

    扫描 tools.py 模块中所有被 @tool 装饰的函数
    返回元组以支持 lru_cache
    """
    import sys

    module = sys.modules.get("cufel_deepagent.tools.tools")
    if module is None:
        return ()

    tools = []
    for name in dir(module):
        if name.startswith("_") or name in ["tool", "tool_registry"]:
            continue
        obj = getattr(module, name)
        if _is_tool(obj):
            tools.append(obj)

    return tuple(tools)


class _NativeToolsList:
    """动态工具列表，支持列表协议（向后兼容）"""

    def __iter__(self) -> object:
        """支持迭代"""
        return iter(_get_cached_native_tools())

    def __len__(self) -> int:
        """支持 len()"""
        return len(_get_cached_native_tools())

    def __getitem__(self, index: int) -> Any:
        """支持索引访问"""
        return _get_cached_native_tools()[index]

    def __repr__(self) -> str:
        """支持 repr()"""
        return repr(_get_cached_native_tools())

    def clear_cache(self) -> None:
        """清空缓存"""
        _get_cached_native_tools.cache_clear()


# 实例化动态工具列表
NATIVE_TOOLS = _NativeToolsList()


# 工具中断配置映射（用于 agent.py 中的 interrupt_on）
TOOL_INTERRUPT_CONFIG = {
    "web_search": {"allowed_decisions": ["approve", "edit", "reject"]},
    "database_search": {"allowed_decisions": ["approve", "reject"]},
    "get_company_profile": False,
    # MCP 工具默认直接执行（可以后续根据需要调整）
}


def get_interrupt_config() -> dict[str, Any]:
    """获取工具中断配置的映射

    这个函数可以被 agent.py 使用来动态生成 interrupt_on 配置
    """
    config = {}

    # 添加内置工具的配置
    for tool_name, interrupt_setting in TOOL_INTERRUPT_CONFIG.items():
        config[tool_name] = interrupt_setting

    # 为所有动态收集的工具设置默认配置（只读工具）
    # 这样新添加的工具默认不需要用户确认
    all_tools = list(NATIVE_TOOLS)
    for tool_obj in all_tools:
        tool_name = tool_obj.name
        if tool_name not in config:
            # 默认为 False（直接执行）
            config[tool_name] = False

    return config


def get_all_native_tools() -> list[Any]:
    """获取所有原生工具"""
    return list(NATIVE_TOOLS)


def clear_native_tools_cache() -> None:
    """清空原生工具缓存"""
    NATIVE_TOOLS.clear_cache()
