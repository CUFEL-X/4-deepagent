"""
API 凭证验证测试

测试 .env 文件中的 API 配置是否正确，以及是否能正常调用

运行：
    uv run pytest tests/test_api_credentials.py -v
"""

import os
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


@pytest.mark.integration
class TestQWenAPI:
    """测试 QWen API 配置和调用"""

    def test_qwen_api_key_exists(self):
        """验证 QWEN_API 环境变量已配置"""
        api_key = os.getenv("QWEN_API")
        assert api_key is not None, "QWEN_API 环境变量未配置"
        assert len(api_key) > 0, "QWEN_API 环境变量为空"
        # 验证格式（QWen API key 通常以 sk- 开头）
        assert api_key.startswith("sk-"), "QWEN_API 格式可能不正确（应以 sk- 开头）"

    def test_qwen_model_exists(self):
        """验证 QWEN_MODEL 环境变量已配置"""
        model = os.getenv("QWEN_MODEL")
        assert model is not None, "QWEN_MODEL 环境变量未配置"
        assert len(model) > 0, "QWEN_MODEL 环境变量为空"

    def test_qwen_url_exists(self):
        """验证 QWEN_URL 环境变量已配置"""
        url = os.getenv("QWEN_URL")
        assert url is not None, "QWEN_URL 环境变量未配置"
        assert len(url) > 0, "QWEN_URL 环境变量为空"
        # 验证是有效的 URL 格式
        assert url.startswith("http"), "QWEN_URL 应该是有效的 HTTP URL"

    @pytest.mark.asyncio
    async def test_qwen_api_connection_mock(self):
        """测试 QWen API 连接（Mock 方式）"""
        from langchain_openai import ChatOpenAI

        # 获取配置
        api_key = os.getenv("QWEN_API")
        model = os.getenv("QWEN_MODEL")
        url = os.getenv("QWEN_URL")

        # 创建模型实例（不实际调用）
        llm = ChatOpenAI(
            model=model,
            api_key=api_key,
            base_url=url,
            temperature=0,
        )

        # 验证模型属性
        assert llm.model_name == model or llm.model == model
        assert llm.temperature == 0


@pytest.mark.integration
class TestDashScopeAPI:
    """测试 DashScope API 配置"""

    def test_dashscope_uses_qwen_api(self):
        """验证 DashScope 使用 QWEN_API"""
        api_key = os.getenv("QWEN_API")
        # DashScope 和 QWen 使用相同的 API
        assert api_key is not None, "DashScope 需要 QWEN_API 环境变量"

    def test_dashscope_url_configured(self):
        """验证 DashScope URL 配置正确"""
        import dashscope

        expected_url = "https://dashscope.aliyuncs.com/api/v1"
        actual_url = dashscope.base_http_api_url

        assert actual_url == expected_url, f"DashScope URL 应为 {expected_url}"


@pytest.mark.unit
class TestBochaAPI:
    """测试 Bocha Web Search API 配置"""

    def test_bocha_api_key_optional(self):
        """验证 BOCHA_API_KEY 是可选的"""
        api_key = os.getenv("BOCHA_API_KEY")
        # BOCHA_API_KEY 是可选的，可以为空
        assert api_key is None or isinstance(api_key, str), "BOCHA_API_KEY 应该是字符串或 None"


@pytest.mark.unit
class TestCredentialValidation:
    """测试凭证验证功能"""

    def test_config_validate_credentials(self):
        """测试 Config.validate_credentials() 函数"""
        from cufel_deepagent.config import Config

        result = Config.validate_credentials()

        assert isinstance(result, dict), "验证结果应该是字典"
        assert "valid" in result, "验证结果应包含 'valid' 字段"
        assert "missing" in result, "验证结果应包含 'missing' 字段"
        assert "warnings" in result, "验证结果应包含 'warnings' 字段"
        assert "info" in result, "验证结果应包含 'info' 字段"

    def test_required_credentials(self):
        """测试必需凭证检查"""
        from cufel_deepagent.config import Config

        result = Config.validate_credentials()

        # 必需凭证不应缺失
        if result["missing"]:
            pytest.skip(f"缺少必需凭证: {result['missing']}")

        assert result["valid"], f"凭证验证失败: {result['missing']}"


@pytest.mark.unit
class TestAPIEndpoint:
    """测试 API 端点配置"""

    def test_qwen_url_is_reachable_format(self):
        """验证 QWEN_URL 格式正确"""
        url = os.getenv("QWEN_URL")

        if url is None:
            pytest.skip("QWEN_URL 未配置")

        # 验证 URL 格式
        from urllib.parse import urlparse

        parsed = urlparse(url)
        assert parsed.scheme in ["http", "https"], "URL 应该是 http 或 https"
        assert parsed.netloc, "URL 应该包含域名"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
