"""
MCP 服务器配置

定义所有可用的 MCP 服务器及其配置信息
"""

import os
from pathlib import Path

# MCP 服务器配置 - 保持简单，类似 Claude Code
MCP_SERVERS_CONFIG = {
    "fetch": {
        "command": "uvx",
        "args": ["mcp-server-fetch"],
        "transport": "stdio",
    },
    # # 黄金交易教学服务器
    # "gold_server": {
    #     "command": os.sys.executable,
    #     "args": [str(Path(__file__).parent / "servers" / "gold_server.py")],
    #     "transport": "stdio",
    # },
    # 证券持仓管理系统（示例 MCP 服务器）
    "stock_server": {
        "command": os.sys.executable,
        "args": [str(Path(__file__).parent / "servers" / "stock_server.py")],
        "transport": "stdio",
    },
    # "a-share-mcp": {
    #   "command": r"D:\a-share-mcp-is-just-i-need\.venv\Scripts\python.exe",
    #   "args": [
    #     r"D:\a-share-mcp-is-just-i-need\mcp_server.py"
    #   ],
    #   "transport": "stdio",
    #   "env": {
    #     "PYTHONPATH": r"D:\a-share-mcp-is-just-i-need\src"
    #   }}
}
