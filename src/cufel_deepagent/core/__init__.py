"""核心模块初始化"""

from .agent import setup_agent
from cufel_deepagent.tools import (
    MCP_TOOLS,
    NATIVE_TOOLS,
)

__all__ = [
    "setup_agent",
    "MCP_TOOLS",
    "NATIVE_TOOLS",
]
