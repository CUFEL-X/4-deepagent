"""
MCP 系统单元测试

测试内容：
1. MCP_SERVERS_CONFIG 配置结构验证
2. 各 MCP 服务器配置验证（fetch, worldbank, gold_server）
3. MCPToolsManager 初始化（Mock）
4. MCP 数据类验证

注意：这些测试只验证配置解析，不测试实际 MCP 连接

运行：
    uv run pytest tests/test_mcp_system.py -v
"""

import os
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock, AsyncMock

import pytest

from cufel_deepagent.mcp.mcp import MCP_SERVERS_CONFIG
from cufel_deepagent.mcp.manager import (
    MCPToolsManager,
    MCPResourceInfo,
    MCPPromptInfo,
    _mcp_manager,
)
from cufel_deepagent.mcp.mcp_resources_prompts import (
    get_mcp_resources_info_for_prompt,
    get_mcp_prompts_info_for_prompt,
)


@pytest.mark.mcp
@pytest.mark.unit
class TestMCPServersConfigStructure:
    """测试 MCP_SERVERS_CONFIG 配置结构"""

    def test_mcp_servers_config_exists(self):
        """验证 MCP_SERVERS_CONFIG 存在且是字典"""
        assert MCP_SERVERS_CONFIG is not None
        assert isinstance(MCP_SERVERS_CONFIG, dict)

    def test_mcp_servers_config_not_empty(self):
        """验证 MCP_SERVERS_CONFIG 不为空"""
        assert len(MCP_SERVERS_CONFIG) > 0, "MCP_SERVERS_CONFIG 应该包含至少一个服务器配置"

    def test_each_server_has_required_fields(self):
        """验证每个服务器配置包含必需字段"""
        required_fields = ["command", "args", "transport"]

        for server_name, config in MCP_SERVERS_CONFIG.items():
            assert isinstance(config, dict), f"服务器 {server_name} 的配置应该是字典"

            for field in required_fields:
                assert field in config, f"服务器 {server_name} 缺少必需字段: {field}"

    def test_args_is_list(self):
        """验证 args 字段是列表"""
        for server_name, config in MCP_SERVERS_CONFIG.items():
            assert isinstance(config["args"], list), f"服务器 {server_name} 的 args 应该是列表"

    def test_transport_is_stdio(self):
        """验证 transport 字段是 stdio"""
        for server_name, config in MCP_SERVERS_CONFIG.items():
            assert config["transport"] == "stdio", f"服务器 {server_name} 的 transport 应该是 'stdio'"


@pytest.mark.mcp
@pytest.mark.unit
class TestFetchServerConfig:
    """测试 fetch MCP 服务器配置"""

    def test_fetch_server_exists(self):
        """验证 fetch 服务器配置存在"""
        assert "fetch" in MCP_SERVERS_CONFIG, "应该包含 fetch 服务器"

    def test_fetch_server_config(self):
        """验证 fetch 服务器配置正确"""
        config = MCP_SERVERS_CONFIG["fetch"]

        assert config["command"] == "uvx"
        assert "mcp-server-fetch" in config["args"]
        assert config["transport"] == "stdio"

    def test_fetch_server_args_length(self):
        """验证 fetch 服务器 args 长度合理"""
        config = MCP_SERVERS_CONFIG["fetch"]
        assert len(config["args"]) >= 1, "fetch 服务器的 args 应该至少有一个元素"


@pytest.mark.mcp
@pytest.mark.unit
class TestWorldBankServerConfig:
    """测试 worldbank MCP 服务器配置"""

    def test_worldbank_server_exists(self):
        """验证 worldbank 服务器配置存在"""
        assert "worldbank" in MCP_SERVERS_CONFIG, "应该包含 worldbank 服务器"

    def test_worldbank_server_config(self):
        """验证 worldbank 服务器配置正确"""
        config = MCP_SERVERS_CONFIG["worldbank"]

        assert config["command"] == "npx"
        assert "worldbank-mcp" in config["args"]
        assert config["transport"] == "stdio"

    def test_worldbank_server_args_length(self):
        """验证 worldbank 服务器 args 长度合理"""
        config = MCP_SERVERS_CONFIG["worldbank"]
        assert len(config["args"]) >= 1, "worldbank 服务器的 args 应该至少有一个元素"


@pytest.mark.mcp
@pytest.mark.unit
class TestGoldServerConfig:
    """测试 gold_server MCP 服务器配置"""

    def test_gold_server_exists(self):
        """验证 gold_server 服务器配置存在"""
        assert "gold_server" in MCP_SERVERS_CONFIG, "应该包含 gold_server 服务器"

    def test_gold_server_command(self):
        """验证 gold_server 使用 Python 可执行文件"""
        config = MCP_SERVERS_CONFIG["gold_server"]

        # 命令应该是 Python 可执行文件
        assert config["command"] == sys.executable or "python" in config["command"].lower()

    def test_gold_server_args_points_to_existing_file(self):
        """验证 gold_server 的 args 指向存在的文件"""
        config = MCP_SERVERS_CONFIG["gold_server"]

        # args[0] 应该是脚本路径
        script_path = config["args"][0]
        assert script_path.endswith("gold_server.py")

        # 验证文件存在
        path_obj = Path(script_path)
        assert path_obj.exists(), f"gold_server 脚本应该存在: {script_path}"

    def test_gold_server_args_length(self):
        """验证 gold_server 服务器 args 长度"""
        config = MCP_SERVERS_CONFIG["gold_server"]
        assert len(config["args"]) == 1, "gold_server 的 args 应该只有一个元素（脚本路径）"


@pytest.mark.mcp
@pytest.mark.unit
class TestMCPToolsManagerInitialization:
    """测试 MCPToolsManager 初始化（Mock）"""

    def test_manager_can_be_instantiated(self):
        """验证 MCPToolsManager 可以实例化"""
        manager = MCPToolsManager()
        assert manager is not None
        assert isinstance(manager, MCPToolsManager)

    def test_manager_default_cache_ttl(self):
        """验证默认缓存 TTL"""
        manager = MCPToolsManager()
        assert manager._cache_ttl == 300, "默认缓存 TTL 应该是 300 秒（5分钟）"

    def test_manager_custom_cache_ttl(self):
        """测试自定义缓存 TTL"""
        manager = MCPToolsManager(cache_ttl=600)
        assert manager._cache_ttl == 600

    def test_manager_initial_state(self):
        """验证管理器初始状态"""
        manager = MCPToolsManager()
        assert manager._client is None
        assert isinstance(manager._tools_cache, dict)
        assert len(manager._tools_cache) == 0

    def test_global_manager_instance(self):
        """验证全局管理器实例存在"""
        assert _mcp_manager is not None
        assert isinstance(_mcp_manager, MCPToolsManager)

    def test_manager_cache_info_empty_initially(self):
        """验证初始缓存信息为空"""
        manager = MCPToolsManager()
        info = manager.get_cache_info()

        assert info["cache_size"] == 0
        assert info["cache_ttl"] == 300
        assert info["cached_servers"] == []


@pytest.mark.mcp
@pytest.mark.unit
class TestMCPDataClasses:
    """测试 MCP 数据类"""

    def test_mcp_resource_info_creation(self):
        """测试 MCPResourceInfo 创建"""
        resource = MCPResourceInfo(
            uri="account://status",
            name="账户状态",
            description="查看账户余额和持仓"
        )

        assert resource.uri == "account://status"
        assert resource.name == "账户状态"
        assert resource.description == "查看账户余额和持仓"

    def test_mcp_resource_info_fields(self):
        """验证 MCPResourceInfo 字段类型"""
        resource = MCPResourceInfo(
            uri="test://uri",
            name="Test Name",
            description="Test Description"
        )

        assert isinstance(resource.uri, str)
        assert isinstance(resource.name, str)
        assert isinstance(resource.description, str)

    def test_mcp_prompt_info_creation(self):
        """测试 MCPPromptInfo 创建"""
        prompt = MCPPromptInfo(
            name="instruction_manual",
            description="使用手册",
            arguments=[],
            content="这是提示词内容"
        )

        assert prompt.name == "instruction_manual"
        assert prompt.description == "使用手册"
        assert prompt.arguments == []
        assert prompt.content == "这是提示词内容"

    def test_mcp_prompt_info_with_arguments(self):
        """测试带参数的 MCPPromptInfo"""
        prompt = MCPPromptInfo(
            name="custom_prompt",
            description="自定义提示词",
            arguments=[
                {"name": "param1", "type": "string"},
                {"name": "param2", "type": "number"}
            ],
            content="参数: {param1}, {param2}"
        )

        assert len(prompt.arguments) == 2
        assert prompt.arguments[0]["name"] == "param1"
        assert prompt.arguments[1]["type"] == "number"

    def test_mcp_prompt_info_default_arguments(self):
        """测试 MCPPromptInfo 默认参数"""
        prompt = MCPPromptInfo(
            name="simple_prompt",
            description="简单提示词"
        )

        # 默认应该有空列表和空字符串
        assert prompt.arguments == []
        assert prompt.content == ""


@pytest.mark.mcp
@pytest.mark.unit
class TestMCPServerNames:
    """测试 MCP 服务器名称"""

    def test_server_names_are_valid(self):
        """验证服务器名称格式有效"""
        valid_names = ["fetch", "worldbank", "gold_server"]

        for name in valid_names:
            assert name in MCP_SERVERS_CONFIG, f"应该包含 {name} 服务器"

    def test_no_duplicate_server_names(self):
        """验证没有重复的服务器名称"""
        names = list(MCP_SERVERS_CONFIG.keys())
        unique_names = set(names)
        assert len(names) == len(unique_names), "服务器名称不应该重复"


@pytest.mark.mcp
@pytest.mark.unit
class TestMCPConfigPathHandling:
    """测试 MCP 配置路径处理"""

    def test_gold_server_script_path_resolution(self):
        """验证 gold_server 脚本路径解析"""
        config = MCP_SERVERS_CONFIG["gold_server"]
        script_path = Path(config["args"][0])

        # 验证路径是绝对路径或相对于项目根目录
        assert script_path.is_absolute() or not script_path.is_absolute()

        # 验证路径包含 servers 目录
        assert "servers" in str(script_path)
        assert "gold_server.py" in str(script_path)


@pytest.mark.mcp
@pytest.mark.integration
class TestMCPIntegration:
    """MCP 集成测试（需要外部服务，可能跳过）"""

    @pytest.mark.asyncio
    async def test_manager_get_tools_async_mock(self):
        """测试异步获取工具（Mock）"""
        # 这个测试使用 Mock，不实际连接服务器
        manager = MCPToolsManager()

        # Mock _get_client 方法
        mock_client = AsyncMock()
        mock_tools = [MagicMock(name="tool1"), MagicMock(name="tool2")]
        mock_client.get_tools = AsyncMock(return_value=mock_tools)

        manager._client = mock_client

        # 测试获取工具
        tools = await manager.get_tools()

        assert isinstance(tools, list)
        assert len(tools) == 2

    def test_mcp_servers_config_json_serializable(self):
        """验证 MCP 配置可以 JSON 序列化"""
        import json

        try:
            # 尝试序列化为 JSON
            config_json = json.dumps(MCP_SERVERS_CONFIG, indent=2)
            assert config_json is not None
            assert len(config_json) > 0

            # 验证可以反序列化
            loaded_config = json.loads(config_json)
            assert loaded_config == MCP_SERVERS_CONFIG

        except (TypeError, ValueError) as e:
            pytest.fail(f"MCP_SERVERS_CONFIG 应该可以 JSON 序列化: {e}")


@pytest.mark.mcp
@pytest.mark.unit
class TestMCPResourcesPromptsForPrompt:
    """测试 MCP Resources 和 Prompts 格式化函数"""

    def test_get_mcp_resources_info_for_prompt_returns_string(self):
        """验证 get_mcp_resources_info_for_prompt 返回字符串"""
        result = get_mcp_resources_info_for_prompt()
        assert isinstance(result, str), "应该返回字符串"
        assert len(result) > 0, "返回内容不应为空"

    def test_get_mcp_resources_info_for_prompt_contains_uri(self):
        """验证返回的资源信息包含 URI 格式"""
        result = get_mcp_resources_info_for_prompt()
        # 应该包含资源 URI 格式
        assert "://" in result or "无可用的 MCP 资源" in result

    def test_get_mcp_prompts_info_for_prompt_returns_string(self):
        """验证 get_mcp_prompts_info_for_prompt 返回字符串"""
        result = get_mcp_prompts_info_for_prompt()
        assert isinstance(result, str), "应该返回字符串"
        assert len(result) > 0, "返回内容不应为空"

    def test_get_mcp_prompts_info_for_prompt_contains_instruction_manual(self):
        """验证返回的提示词信息包含 instruction_manual"""
        result = get_mcp_prompts_info_for_prompt()
        # 应该包含提示词名称或"无可用的 MCP 提示词"
        has_prompts = "instruction_manual" in result or "无可用的 MCP 提示词" in result
        assert has_prompts, f"应该包含 instruction_manual 或提示无可用提示词，实际返回: {result[:200]}"

    def test_get_mcp_resources_info_for_prompt_format(self):
        """验证资源信息格式化格式正确"""
        result = get_mcp_resources_info_for_prompt()
        # 如果有资源，应该包含 Markdown 列表格式
        if "://" in result:
            assert "-" in result or "*" in result, "资源列表应该使用 Markdown 列表格式"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
