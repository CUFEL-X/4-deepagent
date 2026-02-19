"""
Tools 模块

提供原生工具和 MCP 工具的访问接口

子模块：
- registry: 工具注册和动态收集
- mcp_tools: MCP 工具管理
- tools: 原生工具定义
"""

# 直接导入所有工具和工具列表
from .registry import (
    NATIVE_TOOLS,
    get_interrupt_config,
    get_all_native_tools,
    clear_native_tools_cache,
)
from .mcp_tools import (
    MCP_TOOLS,
    get_mcp_tools,
    clear_mcp_tools_cache,
)

# 动态导入 tools.py 中的所有工具函数和对象
# 这样修改 tools.py 后无需修改此文件
from cufel_deepagent.tools import tools as _tools_module

# 动态获取 tools.py 中导出的所有公共名称（不含下划线开头）
__all__ = [
    name for name in dir(_tools_module)
    if not name.startswith("_") and name != "tool"
]

# 将 tools.py 中的所有公共工具和函数导入到当前命名空间
for name in __all__:
    obj = getattr(_tools_module, name)
    # 只导入实际的工具函数（避免重复导入工具列表）
    if name not in ("NATIVE_TOOLS", "MCP_TOOLS"):
        globals()[name] = obj
