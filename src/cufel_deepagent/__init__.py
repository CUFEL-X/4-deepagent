"""
CufelDeepAgent - 深度 Agent 框架

一个功能强大的 AI Agent 框架，支持多工具调用、SubAgent 协作、REPL 交互等功能。
"""

from typing import TYPE_CHECKING

__version__ = "0.1.0"

# 主要导出 - 用户最常用的 API
from cufel_deepagent.repl.interactive import run_interactive_mode, run_single_chat
from cufel_deepagent.core.agent import setup_agent
from cufel_deepagent.config import Config

# 类型检查时导入（避免运行时循环依赖）
if TYPE_CHECKING:
    from cufel_deepagent.repl.display import AgentDisplay, StepLogger
    from cufel_deepagent.mcp import MCPToolsManager
    from cufel_deepagent.tools import NATIVE_TOOLS, MCP_TOOLS


__all__ = [
    # 主要 API - 用户最常用
    "run_interactive_mode",
    "run_single_chat",
    "setup_agent",
    "Config",
    # 类型检查导入
    "AgentDisplay",
    "StepLogger",
    "MCPToolsManager",
    "NATIVE_TOOLS",
    "MCP_TOOLS",
]
