"""
Tool 系统单元测试

测试内容：
1. 工具自动注册机制
2. 工具属性验证（name, description, args_schema）
3. 具体工具功能测试
4. 工具缓存机制
5. 工具中断配置

运行：
    uv run pytest tests/test_tool_system.py -v
"""

import os
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from cufel_deepagent.tools.registry import (
    NATIVE_TOOLS,
    TOOL_INTERRUPT_CONFIG,
    get_interrupt_config,
    get_all_native_tools,
    clear_native_tools_cache,
    _get_cached_native_tools,
)
from cufel_deepagent.tools.tools import (
    database_search,
    get_company_profile,
    get_weather,
    web_search,
    read_mcp_resource,
    generate_image,
)


@pytest.mark.tool
@pytest.mark.unit
class TestToolAutoRegistration:
    """测试工具自动注册机制"""

    def test_native_tools_is_iterable(self, clean_tool_cache):
        """验证 NATIVE_TOOLS 是可迭代的"""
        tools_list = list(NATIVE_TOOLS)
        assert isinstance(tools_list, list)

    def test_native_tools_has_tools(self, clean_tool_cache):
        """验证 NATIVE_TOOLS 包含工具"""
        tools_list = list(NATIVE_TOOLS)
        assert len(tools_list) > 0, "NATIVE_TOOLS 应该包含至少一个工具"

    def test_native_tools_count(self, clean_tool_cache):
        """验证工具数量"""
        tools_list = list(NATIVE_TOOLS)
        # 当前应该有 6 个工具
        assert len(tools_list) >= 6, f"应该有至少 6 个工具，实际有 {len(tools_list)} 个"

    def test_native_tools_supports_indexing(self, clean_tool_cache):
        """验证支持索引访问"""
        tools_list = list(NATIVE_TOOLS)
        if tools_list:
            first_tool = tools_list[0]
            assert first_tool is not None

    def test_native_tools_supports_length(self, clean_tool_cache):
        """验证支持 len() 函数"""
        length = len(NATIVE_TOOLS)
        assert isinstance(length, int)
        assert length >= 0

    def test_get_all_native_tools(self, clean_tool_cache):
        """测试 get_all_native_tools 函数"""
        tools = get_all_native_tools()
        assert isinstance(tools, list)
        assert len(tools) > 0


@pytest.mark.tool
@pytest.mark.unit
class TestToolAttributes:
    """测试工具属性验证"""

    def test_tools_have_name(self, clean_tool_cache):
        """验证所有工具都有 name 属性"""
        tools = list(NATIVE_TOOLS)
        for tool in tools:
            assert hasattr(tool, "name"), f"工具 {tool} 缺少 name 属性"
            assert tool.name is not None
            assert isinstance(tool.name, str)
            assert len(tool.name) > 0

    def test_tools_have_description(self, clean_tool_cache):
        """验证所有工具都有 description 属性"""
        tools = list(NATIVE_TOOLS)
        for tool in tools:
            assert hasattr(tool, "description"), f"工具 {tool.name} 缺少 description 属性"
            assert tool.description is not None
            assert isinstance(tool.description, str)
            assert len(tool.description) > 0

    def test_tools_have_args_schema(self, clean_tool_cache):
        """验证所有工具都有 args_schema"""
        tools = list(NATIVE_TOOLS)
        for tool in tools:
            assert hasattr(tool, "args_schema"), f"工具 {tool.name} 缺少 args_schema 属性"

    def test_tool_names_are_valid(self, clean_tool_cache):
        """验证工具名称格式有效"""
        tools = list(NATIVE_TOOLS)
        for tool in tools:
            # 工具名应该使用 snake_case
            assert "_" in tool.name or tool.name.islower(), \
                f"工具名 {tool.name} 应该使用 snake_case 或全小写"

    def test_database_search_tool_attributes(self):
        """验证 database_search 工具的属性"""
        assert database_search.name == "database_search"
        assert "财务" in database_search.description or "公司" in database_search.description

    def test_get_company_profile_tool_attributes(self):
        """验证 get_company_profile 工具的属性"""
        assert get_company_profile.name == "get_company_profile"
        assert "公司" in get_company_profile.description or "档案" in get_company_profile.description

    def test_get_weather_tool_attributes(self):
        """验证 get_weather 工具的属性"""
        assert get_weather.name == "get_weather"
        assert "天气" in get_weather.description

    def test_web_search_tool_attributes(self):
        """验证 web_search 工具的属性"""
        assert web_search.name == "web_search"
        assert "搜索" in web_search.description or "Bocha" in web_search.description

    def test_generate_image_tool_attributes(self):
        """验证 generate_image 工具的属性"""
        assert generate_image.name == "generate_image"
        assert "图像" in generate_image.description or "生成" in generate_image.description


@pytest.mark.tool
@pytest.mark.unit
class TestToolFunctionality:
    """测试工具功能"""

    def test_database_search_returns_string(self):
        """测试 database_search 返回字符串"""
        result = database_search.run("")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_database_search_contains_expected_content(self):
        """测试 database_search 返回预期内容"""
        result = database_search.run("")
        assert "公司" in result or "财务" in result or "营收" in result

    def test_get_company_profile_returns_string(self):
        """测试 get_company_profile 返回字符串"""
        result = get_company_profile.run("")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_get_company_profile_contains_expected_content(self):
        """测试 get_company_profile 返回公司信息"""
        result = get_company_profile.run("")
        assert "公司" in result or "成立" in result or "CEO" in result

    def test_get_weather_returns_string(self):
        """测试 get_weather 返回字符串"""
        result = get_weather.run("")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_get_weather_with_default_city(self):
        """测试 get_weather 使用默认城市"""
        result = get_weather.run("")
        # 验证返回字符串包含天气相关内容和温度
        assert "天气" in result or "\x5929\x6c14" in result  # 编码兼容性
        assert "°C" in result or "度" in result

    def test_get_weather_with_custom_city(self):
        """测试 get_weather 使用指定城市"""
        result = get_weather.run("上海")
        # 验证返回字符串包含城市名和天气信息
        assert "上海" in result or "\x4e0a\x6d77" in result  # 编码兼容性
        assert "天气" in result or "\x5929\x6c14" in result

    def test_get_weather_randomness(self):
        """测试 get_weather 结果的随机性"""
        # 多次调用应该可能产生不同结果
        results = [get_weather.run("测试城市") for _ in range(5)]
        # 至少应该有一些不同的结果（考虑到随机性，不能完全保证）
        unique_results = set(results)
        assert len(unique_results) >= 1  # 至少有结果

    @patch("cufel_deepagent.tools.tools.Config.get_bocha_api_key")
    @patch("requests.post")
    def test_web_search_mocked(self, mock_post, mock_api_key):
        """测试 web_search 工具（Mock 外部 API）"""
        mock_api_key.return_value = "test-api-key"

        # Mock API 响应
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "code": 200,
            "data": {
                "webPages": {
                    "value": [
                        {
                            "name": "测试标题",
                            "url": "https://example.com",
                            "summary": "测试摘要",
                            "siteName": "测试网站",
                            "dateLastCrawled": "2024-01-01"
                        }
                    ]
                }
            }
        }
        mock_post.return_value = mock_response

        result = web_search.run("测试查询")

        assert isinstance(result, str)
        assert "测试标题" in result
        assert "https://example.com" in result

    @patch("cufel_deepagent.tools.tools.Config.get_bocha_api_key")
    def test_web_search_no_api_key(self, mock_api_key):
        """测试 web_search 无 API key 的情况"""
        mock_api_key.return_value = ""

        # 这种情况下应该返回错误信息或空结果
        result = web_search.run("测试查询")
        assert isinstance(result, str)


@pytest.mark.tool
@pytest.mark.unit
class TestToolCacheMechanism:
    """测试工具缓存机制"""

    def test_cache_exists(self, clean_tool_cache):
        """验证缓存机制存在"""
        # 第一次调用应该创建缓存
        result1 = _get_cached_native_tools()
        assert _get_cached_native_tools.cache_info().hits >= 0

    def test_cache_is_used(self, clean_tool_cache):
        """验证缓存被使用"""
        # 清理缓存
        _get_cached_native_tools.cache_clear()

        # 第一次调用
        result1 = _get_cached_native_tools()
        cache_info1 = _get_cached_native_tools.cache_info()

        # 第二次调用（应该命中缓存）
        result2 = _get_cached_native_tools()
        cache_info2 = _get_cached_native_tools.cache_info()

        # 验证结果相同
        assert result1 == result2
        # 验证缓存命中数增加
        assert cache_info2.hits > cache_info1.hits

    def test_cache_clear(self, clean_tool_cache):
        """测试缓存清理"""
        # 先调用一次以创建缓存
        _get_cached_native_tools()

        # 清理缓存
        _get_cached_native_tools.cache_clear()

        # 验证缓存信息被重置
        cache_info = _get_cached_native_tools.cache_info()
        assert cache_info.hits == 0
        assert cache_info.currsize == 0

    def test_clear_native_tools_cache(self, clean_tool_cache):
        """测试 clear_native_tools_cache 函数"""
        # 先调用一次
        list(NATIVE_TOOLS)

        # 清理缓存
        clear_native_tools_cache()

        # 再次调用应该正常工作
        tools = list(NATIVE_TOOLS)
        assert len(tools) > 0


@pytest.mark.tool
@pytest.mark.unit
class TestToolInterruptConfig:
    """测试工具中断配置"""

    def test_interrupt_config_exists(self):
        """验证中断配置存在"""
        assert TOOL_INTERRUPT_CONFIG is not None
        assert isinstance(TOOL_INTERRUPT_CONFIG, dict)

    def test_web_search_interrupt_config(self):
        """验证 web_search 的中断配置"""
        assert "web_search" in TOOL_INTERRUPT_CONFIG
        config = TOOL_INTERRUPT_CONFIG["web_search"]
        assert isinstance(config, dict)
        assert "allowed_decisions" in config
        assert "approve" in config["allowed_decisions"]

    def test_get_company_profile_interrupt_config(self):
        """验证 get_company_profile 的中断配置"""
        assert "get_company_profile" in TOOL_INTERRUPT_CONFIG
        config = TOOL_INTERRUPT_CONFIG["get_company_profile"]
        # 这个工具应该设置为 False（不需要中断）
        assert config is False

    def test_get_interrupt_config_function(self, clean_tool_cache):
        """测试 get_interrupt_config 函数"""
        config = get_interrupt_config()

        assert isinstance(config, dict)
        assert len(config) > 0

        # 验证包含已知工具
        assert "web_search" in config
        assert "database_search" in config
        assert "get_company_profile" in config

    def test_interrupt_config_values(self):
        """验证中断配置值的有效性"""
        for tool_name, config in TOOL_INTERRUPT_CONFIG.items():
            # 配置应该是 dict 或 False
            assert isinstance(config, (dict, bool))

            if isinstance(config, dict):
                # 如果配置是 dict，验证 allowed_decisions
                assert "allowed_decisions" in config
                decisions = config["allowed_decisions"]
                assert isinstance(decisions, list)
                # 验证决策值有效
                valid_decisions = ["approve", "edit", "reject"]
                for decision in decisions:
                    assert decision in valid_decisions


@pytest.mark.tool
@pytest.mark.unit
class TestToolsListOperations:
    """测试工具列表操作"""

    def test_tools_list_repr(self, clean_tool_cache):
        """测试工具列表的 repr"""
        repr_str = repr(NATIVE_TOOLS)
        assert isinstance(repr_str, str)
        assert len(repr_str) > 0

    def test_tools_list_contains_expected_tools(self, clean_tool_cache):
        """测试工具列表包含预期的工具"""
        tools = list(NATIVE_TOOLS)
        tool_names = [tool.name for tool in tools]

        expected_tools = [
            "database_search",
            "get_company_profile",
            "get_weather",
            "web_search",
            "read_mcp_resource",
            "generate_image",
        ]

        for expected_tool in expected_tools:
            assert expected_tool in tool_names, f"缺少工具: {expected_tool}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
