"""
MCP Resources 和 Prompts 动态获取

提供 MCP Resource 和 Prompt 的动态获取功能，供系统提示词使用
"""

from typing import Any

from cufel_deepagent.mcp.manager import (
    _mcp_manager,
    MCPResourceInfo,
    MCPPromptInfo,
    _get_mcp_resources_info_sync,
    _get_mcp_prompts_info_sync,
)


def get_mcp_resources_info() -> list[MCPResourceInfo]:
    """获取所有 MCP 资源信息（仅元数据，不含内容）

    Returns:
        资源信息列表
    """
    return _get_mcp_resources_info_sync()


def get_mcp_prompts_info() -> list[MCPPromptInfo]:
    """获取所有 MCP 提示词信息（包括内容和描述）

    Returns:
        提示词信息列表
    """
    return _get_mcp_prompts_info_sync()


def get_mcp_resources_info_for_prompt() -> str:
    """生成 MCP Resources 的提示词描述

    Returns:
        格式化的资源描述字符串
    """
    resources = get_mcp_resources_info()
    if not resources:
        return "无可用的 MCP 资源"

    lines = []
    for r in resources:
        lines.append(f"- **{r.uri}**: {r.description}")
    return "\n".join(lines)


def get_mcp_prompts_info_for_prompt() -> str:
    """生成 MCP Prompts 的提示词内容

    Returns:
        格式化的提示词描述字符串
    """
    prompts = get_mcp_prompts_info()
    if not prompts:
        return "无可用的 MCP 提示词"

    lines = []
    for p in prompts:
        lines.append(f"### {p.name}")
        lines.append(f"{p.description}")
        if p.arguments:
            arg_names = ", ".join(a.get("name", "") for a in p.arguments if a.get("name"))
            if arg_names:
                lines.append(f"参数: {arg_names}")
        if p.content:
            lines.append("")
            lines.append("```")
            lines.append(p.content)
            lines.append("```")
        lines.append("")  # 空行分隔

    return "\n".join(lines)


def get_mcp_tools_info_for_prompt() -> str:
    """生成 MCP Tools 的提示词描述

    Returns:
        格式化的工具描述字符串
    """
    from cufel_deepagent.tools.mcp_tools import MCP_TOOLS

    try:
        tools = list(MCP_TOOLS)
    except Exception:
        return "无可用的 MCP 工具"

    if not tools:
        return "无可用的 MCP 工具"

    # 按服务器分组工具（使用工具名解析策略）
    # 由于 tool_name_prefix=True，工具名格式为 "server_toolname"
    from cufel_deepagent.mcp.mcp import MCP_SERVERS_CONFIG
    server_names = set(MCP_SERVERS_CONFIG.keys())

    server_tools = {}
    for tool in tools:
        tool_name = tool.name

        # 从工具名提取服务器名（格式: "server_toolname"）
        # 服务器名可能包含下划线（如 stock_server, a-share-mcp）
        # 需要从右向左逐步匹配
        server = "未知服务器"
        if "_" in tool_name:
            # 尝试从右向左逐步合并，找到匹配的服务器名
            parts = tool_name.split("_")
            for i in range(len(parts) - 1, 0, -1):
                # 尝试组合前半部分作为服务器名
                potential_server = "_".join(parts[:i])
                if potential_server in server_names:
                    server = potential_server
                    # 工具名是剩余部分
                    tool_name = "_".join(parts[i:])
                    break

        if server not in server_tools:
            server_tools[server] = []
        server_tools[server].append((tool_name, tool.description or ""))

    lines = []
    lines.append("### 可用的 MCP 工具")
    lines.append("")
    for server, tool_list in server_tools.items():
        lines.append(f"#### {server}")
        lines.append("")
        for tool_name, desc in tool_list:
            lines.append(f"- **{tool_name}**: {desc}")
        lines.append("")

    return "\n".join(lines)


def get_mcp_all_info_for_prompt() -> str:
    """生成所有 MCP 信息的整合描述（供 system prompt 使用）

    Returns:
        格式化的 MCP 完整描述字符串
    """
    from cufel_deepagent.mcp import MCP_SERVERS_CONFIG
    from cufel_deepagent.tools.mcp_tools import MCP_TOOLS

    lines = []

    # 1. 已配置的服务器
    lines.append("## MCP 服务器总览")
    lines.append("")
    lines.append("### 已配置的服务器")
    lines.append("")
    for server_name, config in MCP_SERVERS_CONFIG.items():
        cmd = config["command"]
        args = " ".join(config["args"]) if isinstance(config["args"], list) else str(config["args"])
        lines.append(f"- **{server_name}**: `{cmd} {args}`")
    lines.append("")

    # 2. 可用的工具
    lines.append("---")
    lines.append("")
    lines.append("### 可用的 MCP 工具")
    lines.append("")
    lines.append("可直接调用的 MCP 工具（无需指定服务器）：")
    lines.append("")

    try:
        tools = list(MCP_TOOLS)
        if tools:
            from cufel_deepagent.mcp.mcp import MCP_SERVERS_CONFIG
            server_names = set(MCP_SERVERS_CONFIG.keys())

            server_tools = {}
            for tool in tools:
                tool_name = tool.name

                # 从工具名提取服务器名（格式: "server_toolname"）
                # 服务器名可能包含下划线（如 stock_server, a-share-mcp）
                # 需要从右向左逐步匹配
                server = "未知服务器"
                if "_" in tool_name:
                    parts = tool_name.split("_")
                    for i in range(len(parts) - 1, 0, -1):
                        potential_server = "_".join(parts[:i])
                        if potential_server in server_names:
                            server = potential_server
                            tool_name = "_".join(parts[i:])
                            break

                if server not in server_tools:
                    server_tools[server] = []
                server_tools[server].append((tool_name, tool.description or ""))

            for server, tool_list in server_tools.items():
                lines.append(f"**{server}**:")
                for tool_name, desc in tool_list:
                    lines.append(f"  - `{tool_name}`: {desc}")
                lines.append("")
        else:
            lines.append("  （暂无工具）")
    except Exception as e:
        lines.append(f"  （加载工具失败：{e}）")

    lines.append("")

    # 3. 可用的资源
    resources = get_mcp_resources_info()
    if resources:
        lines.append("---")
        lines.append("")
        lines.append("### 可用的 MCP 资源 (Resources)")
        lines.append("")
        lines.append("使用 `read_mcp_resource` 工具读取资源内容：")
        lines.append("```")
        lines.append("read_mcp_resource(server_name=\"服务器名\", resource_uri=\"资源URI\")")
        lines.append("```")
        lines.append("")
        for r in resources:
            lines.append(f"- **{r.uri}** ({r.description})")
        lines.append("")

    # 4. MCP 提示词
    prompts = get_mcp_prompts_info()
    if prompts:
        lines.append("---")
        lines.append("")
        lines.append("### MCP 提示词 (Prompts)")
        lines.append("")
        for p in prompts:
            lines.append(f"**{p.name}**")
            lines.append(f"描述: {p.description}")
            if p.content:
                lines.append("")
                lines.append("内容预览:")
                content_preview = p.content[:300] + ("..." if len(p.content) > 300 else "")
                lines.append(f"```\n{content_preview}\n```")
            lines.append("")

    return "\n".join(lines)


__all__ = [
    "get_mcp_resources_info",
    "get_mcp_prompts_info",
    "get_mcp_resources_info_for_prompt",
    "get_mcp_prompts_info_for_prompt",
    "get_mcp_tools_info_for_prompt",
    "get_mcp_all_info_for_prompt",
]
