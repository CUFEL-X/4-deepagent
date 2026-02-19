"""
SubAgent 模块

提供 SubAgent 的装饰、注册和管理功能。

主要组件：
- registry: @subagent 装饰器、SubAgent 注册表和动态收集
- subagents: 具体的 SubAgent 定义

使用示例：
    from cufel_deepagent.subagents import get_all_subagents, subagent

    # 获取所有 SubAgent
    subagents = get_all_subagents()

    # 定义新的 SubAgent
    @subagent(
        name="my-agent",
        description="My custom agent",
        model_config={...},
        system_prompt="..."
    )
    def my_agent():
        pass
"""

from .registry import subagent


# 延迟导入注册表功能
def __getattr__(name):
    """延迟导入机制"""
    if name == "get_all_subagents":
        from .registry import get_all_subagents

        return get_all_subagents
    elif name == "get_subagent_by_name":
        from .registry import get_subagent_by_name

        return get_subagent_by_name
    elif name == "clear_subagents_cache":
        from .registry import clear_subagents_cache

        return clear_subagents_cache
    elif name == "get_registry":
        from .registry import get_registry

        return get_registry
    elif name == "subagents":
        # 避免与子模块名称冲突
        from . import subagents as _subagents_module

        return _subagents_module
    else:
        raise AttributeError(f"module '{__name__}' has no attribute '{name}'")


# 导出主要接口
__all__ = [
    "subagent",
    "get_all_subagents",
    "get_subagent_by_name",
    "clear_subagents_cache",
    "get_registry",
]
