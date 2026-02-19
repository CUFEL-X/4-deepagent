"""
pytest 配置文件

提供测试共享的 fixtures 和配置
"""

import os
import sys
import tempfile
import shutil
import json
from pathlib import Path
from typing import Generator

import pytest

# 确保项目根目录在 sys.path 中
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 禁用 LangSmith tracing
os.environ["LANGCHAIN_TRACING_V2"] = "false"


@pytest.fixture(scope="session")
def project_root_dir() -> Path:
    """返回项目根目录路径"""
    return Path(__file__).parent.parent


@pytest.fixture(scope="function")
def temp_directory() -> Generator[Path, None, None]:
    """创建临时目录，测试后自动清理"""
    temp_dir = Path(tempfile.mkdtemp(prefix="deepagent_test_"))
    yield temp_dir
    # 清理
    if temp_dir.exists():
        shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture(scope="function")
def mock_memory_directory(temp_directory: Path) -> Path:
    """创建模拟的 memory 目录结构"""
    memory_dir = temp_directory / "memories"
    memory_dir.mkdir(parents=True, exist_ok=True)

    # 创建一些测试用的记忆文件
    (memory_dir / "user_profile.txt").write_text("用户姓名: 测试用户\n公司: 测试公司")
    (memory_dir / "preferences.txt").write_text("语言偏好: 中文\n主题: 深色模式")

    return memory_dir


@pytest.fixture(scope="function")
def mock_skills_directory(temp_directory: Path) -> Path:
    """创建模拟的 skills 目录结构"""
    skills_dir = temp_directory / "skills"
    skills_dir.mkdir(parents=True, exist_ok=True)

    # 创建测试用的 skill
    test_skill_dir = skills_dir / "test-skill"
    test_skill_dir.mkdir(exist_ok=True)

    skill_content = """---
name: test-skill
description: 这是一个测试技能，用于验证 Skill 系统
---

# 测试技能

## 目的
验证 Skill 系统能正确解析和加载技能文件。

## 步骤
1. 读取 SKILL.md 文件
2. 解析 YAML frontmatter
3. 验证元数据完整性
"""
    (test_skill_dir / "SKILL.md").write_text(skill_content, encoding="utf-8")

    return skills_dir


@pytest.fixture(scope="function")
def mock_workspace_directory(temp_directory: Path) -> Path:
    """创建模拟的 workspace 目录"""
    workspace_dir = temp_directory / "workspaces"
    workspace_dir.mkdir(parents=True, exist_ok=True)
    return workspace_dir


@pytest.fixture(scope="function")
def clean_tool_cache():
    """清理工具缓存的 fixture"""
    # 在测试前清理缓存
    from cufel_deepagent.tools.registry import _get_cached_native_tools
    _get_cached_native_tools.cache_clear()

    yield

    # 在测试后清理缓存
    _get_cached_native_tools.cache_clear()


@pytest.fixture(scope="function")
def mock_env_vars(monkeypatch):
    """设置测试用的环境变量"""
    env_vars = {
        "QWEN_MODEL": "test-model",
        "QWEN_API": "test-api-key",
        "QWEN_URL": "https://test.example.com/v1",
        "BOCHA_API_KEY": "test-bocha-key",
        "AGENT_NAME": "TestAgent",
        "AGENT_ROLE": "Test Role",
    }

    for key, value in env_vars.items():
        monkeypatch.setenv(key, value)

    return env_vars


@pytest.fixture(scope="function")
def patch_config_directories(monkeypatch, temp_directory: Path, mock_memory_directory: Path,
                           mock_skills_directory: Path, mock_workspace_directory: Path):
    """Patch Config 类的目录方法，使用临时目录"""
    from cufel_deepagent.config import Config

    # 保存原始方法
    original_get_dir = Config.get_dir
    original_get_memory_dir = Config.get_memory_dir
    original_get_skills_dir = Config.get_skills_dir
    original_get_workspace_dir = Config.get_workspace_dir

    # 定义 mock 方法
    def mock_get_dir(dir_type: str):
        if dir_type == "memory":
            return str(mock_memory_directory).replace("\\", "/") + "/"
        elif dir_type == "skills":
            return str(mock_skills_directory).replace("\\", "/") + "/"
        elif dir_type == "workspace":
            return str(mock_workspace_directory).replace("\\", "/") + "/"
        else:
            return original_get_dir(dir_type)

    def mock_get_memory_dir():
        return str(mock_memory_directory).replace("\\", "/") + "/"

    def mock_get_skills_dir():
        return str(mock_skills_directory).replace("\\", "/") + "/"

    def mock_get_workspace_dir():
        return str(mock_workspace_directory).replace("\\", "/") + "/"

    # 应用 monkeypatch
    monkeypatch.setattr(Config, "get_dir", staticmethod(mock_get_dir))
    monkeypatch.setattr(Config, "get_memory_dir", staticmethod(mock_get_memory_dir))
    monkeypatch.setattr(Config, "get_skills_dir", staticmethod(mock_get_skills_dir))
    monkeypatch.setattr(Config, "get_workspace_dir", staticmethod(mock_get_workspace_dir))

    yield {
        "memory": mock_memory_directory,
        "skills": mock_skills_directory,
        "workspace": mock_workspace_directory
    }

    # 恢复原始方法（monkeypatch 会自动恢复，但这里显式说明）


# =============================================================================
# 辅助函数
# =============================================================================

def create_test_skill_file(skill_dir: Path, name: str, description: str, content: str = ""):
    """辅助函数：创建测试用的 SKILL.md 文件"""
    skill_path = skill_dir / name / "SKILL.md"
    skill_path.parent.mkdir(parents=True, exist_ok=True)

    frontmatter = f"""---
name: {name}
description: {description}
---

"""

    full_content = frontmatter + (content or f"# {name}\n\n这是 {name} 技能的内容。\n")
    skill_path.write_text(full_content, encoding="utf-8")

    return skill_path


def create_test_memory_file(memory_dir: Path, filename: str, content: str):
    """辅助函数：创建测试用的记忆文件"""
    memory_file = memory_dir / filename
    memory_file.write_text(content, encoding="utf-8")
    return memory_file


def load_json_file(filepath: Path) -> dict:
    """辅助函数：加载 JSON 文件"""
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json_file(filepath: Path, data: dict):
    """辅助函数：保存 JSON 文件"""
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
