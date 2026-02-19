"""
Memory 系统单元测试

测试内容：
1. 记忆目录管理
2. 记忆文件扫描
3. 对话历史文件路径生成
4. 目录创建功能

运行：
    uv run pytest tests/test_memory_system.py -v
"""

import os
import json
import tempfile
import shutil
from pathlib import Path

import pytest

from cufel_deepagent.config import Config


@pytest.mark.memory
@pytest.mark.unit
class TestMemoryDirectoryManagement:
    """测试记忆目录管理功能"""

    def test_memory_dir_retrieval_basic(self, project_root_dir: Path):
        """测试基本的 memory 目录获取"""
        memory_dir = Config.get_memory_dir()

        # 验证返回非空字符串
        assert memory_dir is not None
        assert isinstance(memory_dir, str)
        assert len(memory_dir) > 0

        # 验证路径以 "/" 结尾
        assert memory_dir.endswith("/")

    def test_memory_dir_is_absolute_path(self, project_root_dir: Path):
        """验证 memory 目录是绝对路径"""
        memory_dir = Config.get_memory_dir()

        # 转换为 Path 对象验证
        path_obj = Path(memory_dir)
        assert path_obj.is_absolute()

    def test_memory_dir_contains_memories(self, project_root_dir: Path):
        """验证 memory 目录路径包含 'memories'"""
        memory_dir = Config.get_memory_dir()

        assert "memories" in memory_dir.lower()

    def test_get_dir_method_for_memory(self):
        """测试通用的 get_dir 方法对 memory 的处理"""
        memory_dir = Config.get_dir("memory")

        assert isinstance(memory_dir, str)
        assert memory_dir.endswith("/")
        assert "memories" in memory_dir.lower()

    def test_get_dir_invalid_type(self):
        """测试 get_dir 对无效类型的处理"""
        with pytest.raises(ValueError) as exc_info:
            Config.get_dir("invalid_type")

        assert "Unknown directory type" in str(exc_info.value)
        assert "invalid_type" in str(exc_info.value)


@pytest.mark.memory
@pytest.mark.unit
class TestMemoryFilesScanning:
    """测试记忆文件扫描功能"""

    def test_get_memory_files_empty_directory(self, temp_directory: Path, monkeypatch):
        """测试空记忆目录返回空列表"""
        # 创建空目录
        empty_memory_dir = temp_directory / "empty_memories"
        empty_memory_dir.mkdir()

        # Mock get_memory_dir
        monkeypatch.setattr(
            Config,
            "get_memory_dir",
            staticmethod(lambda: str(empty_memory_dir).replace("\\", "/") + "/")
        )

        # 执行测试
        memory_files = Config.get_memory_files()

        assert isinstance(memory_files, list)
        assert len(memory_files) == 0

    def test_get_memory_files_finds_txt_files(self, temp_directory: Path, monkeypatch):
        """测试能正确发现 .txt 文件"""
        # 创建临时 memory 目录
        memory_dir = temp_directory / "test_memories"
        memory_dir.mkdir()

        # 创建测试文件
        (memory_dir / "user_profile.txt").write_text("用户名: 测试")
        (memory_dir / "preferences.txt").write_text("主题: 深色")
        (memory_dir / "data.json").write_text('{"key": "value"}')  # 非 txt 文件

        # Mock get_memory_dir
        monkeypatch.setattr(
            Config,
            "get_memory_dir",
            staticmethod(lambda: str(memory_dir).replace("\\", "/") + "/")
        )

        # 执行测试
        memory_files = Config.get_memory_files()

        assert isinstance(memory_files, list)
        assert len(memory_files) == 2  # 只包含 .txt 文件

        # 验证文件路径正确
        for file_path in memory_files:
            assert file_path.endswith(".txt")
            assert "user_profile.txt" in file_path or "preferences.txt" in file_path

    def test_get_memory_files_ignores_subdirectories(self, temp_directory: Path, monkeypatch):
        """测试忽略子目录"""
        memory_dir = temp_directory / "test_memories"
        memory_dir.mkdir()

        # 创建子目录
        subdir = memory_dir / "subdir"
        subdir.mkdir()
        (subdir / "file.txt").write_text("内容")

        # 创建正常文件
        (memory_dir / "root_file.txt").write_text("根目录文件")

        # Mock get_memory_dir
        monkeypatch.setattr(
            Config,
            "get_memory_dir",
            staticmethod(lambda: str(memory_dir).replace("\\", "/") + "/")
        )

        memory_files = Config.get_memory_files()

        # 应该只找到根目录的文件
        assert len(memory_files) == 1
        assert "root_file.txt" in memory_files[0]

    def test_get_memory_files_returns_full_paths(self, temp_directory: Path, monkeypatch):
        """测试返回完整路径"""
        memory_dir = temp_directory / "test_memories"
        memory_dir.mkdir()

        test_file = memory_dir / "test.txt"
        test_file.write_text("测试内容")

        # Mock get_memory_dir
        monkeypatch.setattr(
            Config,
            "get_memory_dir",
            staticmethod(lambda: str(memory_dir).replace("\\", "/") + "/")
        )

        memory_files = Config.get_memory_files()

        assert len(memory_files) == 1
        # 验证返回完整路径
        assert memory_files[0].endswith("test.txt")
        assert str(memory_dir).replace("\\", "/") in memory_files[0]


@pytest.mark.memory
@pytest.mark.unit
class TestConversationHistoryFile:
    """测试对话历史文件路径生成"""

    def test_conversation_history_file_default(self, monkeypatch, temp_directory: Path):
        """测试默认对话历史文件路径"""
        memory_dir = temp_directory / "memories"
        memory_dir.mkdir()

        # Mock get_memory_dir
        monkeypatch.setattr(
            Config,
            "get_memory_dir",
            staticmethod(lambda: str(memory_dir).replace("\\", "/") + "/")
        )

        # 测试默认路径（无 conversation_name）
        history_file = Config.get_conversation_history_file()

        assert isinstance(history_file, str)
        assert "conversation_history.json" in history_file
        assert history_file.endswith(".json")

    def test_conversation_history_file_with_name(self, monkeypatch, temp_directory: Path):
        """测试带名称的对话历史文件路径"""
        memory_dir = temp_directory / "memories"
        memory_dir.mkdir()

        # Mock get_memory_dir
        monkeypatch.setattr(
            Config,
            "get_memory_dir",
            staticmethod(lambda: str(memory_dir).replace("\\", "/") + "/")
        )

        # 测试带 conversation_name
        history_file = Config.get_conversation_history_file("user_alice")

        assert "conversation_history_user_alice.json" in history_file

    def test_conversation_history_file_isolation(self, monkeypatch, temp_directory: Path):
        """测试对话隔离 - 不同名称生成不同路径"""
        memory_dir = temp_directory / "memories"
        memory_dir.mkdir()

        # Mock get_memory_dir
        monkeypatch.setattr(
            Config,
            "get_memory_dir",
            staticmethod(lambda: str(memory_dir).replace("\\", "/") + "/")
        )

        # 生成不同对话的路径
        default_file = Config.get_conversation_history_file()
        alice_file = Config.get_conversation_history_file("alice")
        bob_file = Config.get_conversation_history_file("bob")

        # 验证路径各不相同
        assert default_file != alice_file
        assert default_file != bob_file
        assert alice_file != bob_file

        # 验证都包含 conversation_history
        assert "conversation_history" in default_file
        assert "conversation_history_alice" in alice_file
        assert "conversation_history_bob" in bob_file

    def test_conversation_history_file_in_memory_dir(self, monkeypatch, temp_directory: Path):
        """验证历史文件路径在 memory 目录下"""
        memory_dir = temp_directory / "memories"
        memory_dir.mkdir()

        memory_path_str = str(memory_dir).replace("\\", "/")

        # Mock get_memory_dir
        monkeypatch.setattr(
            Config,
            "get_memory_dir",
            staticmethod(lambda: memory_path_str + "/")
        )

        history_file = Config.get_conversation_history_file()

        # 验证路径包含 memory 目录
        assert memory_path_str in history_file


@pytest.mark.memory
@pytest.mark.unit
class TestEnsureDirectories:
    """测试目录创建功能"""

    def test_ensure_directories_creates_missing_dirs(self, temp_directory: Path, monkeypatch):
        """测试能创建缺失的目录"""
        memory_dir = temp_directory / "new_memories"
        skills_dir = temp_directory / "new_skills"
        workspace_dir = temp_directory / "new_workspace"

        # Mock 所有目录方法
        monkeypatch.setattr(
            Config,
            "get_memory_dir",
            staticmethod(lambda: str(memory_dir).replace("\\", "/") + "/")
        )
        monkeypatch.setattr(
            Config,
            "get_skills_dir",
            staticmethod(lambda: str(skills_dir).replace("\\", "/") + "/")
        )
        monkeypatch.setattr(
            Config,
            "get_workspace_dir",
            staticmethod(lambda: str(workspace_dir).replace("\\", "/") + "/")
        )

        # 确保目录不存在
        assert not memory_dir.exists()
        assert not skills_dir.exists()
        assert not workspace_dir.exists()

        # 执行目录创建
        Config.ensure_directories()

        # 验证目录已创建
        assert memory_dir.exists()
        assert skills_dir.exists()
        assert workspace_dir.exists()

    def test_ensure_directories_handles_existing_dirs(self, temp_directory: Path, monkeypatch):
        """测试处理已存在的目录"""
        memory_dir = temp_directory / "existing_memories"
        skills_dir = temp_directory / "existing_skills"
        workspace_dir = temp_directory / "existing_workspace"

        # 预先创建目录
        memory_dir.mkdir()
        skills_dir.mkdir()
        workspace_dir.mkdir()

        # 在目录中创建文件，验证不会被覆盖
        test_file = memory_dir / "test.txt"
        test_file.write_text("测试内容")

        # Mock 目录方法
        monkeypatch.setattr(
            Config,
            "get_memory_dir",
            staticmethod(lambda: str(memory_dir).replace("\\", "/") + "/")
        )
        monkeypatch.setattr(
            Config,
            "get_skills_dir",
            staticmethod(lambda: str(skills_dir).replace("\\", "/") + "/")
        )
        monkeypatch.setattr(
            Config,
            "get_workspace_dir",
            staticmethod(lambda: str(workspace_dir).replace("\\", "/") + "/")
        )

        # 执行目录创建 - 应该不报错
        Config.ensure_directories()

        # 验证文件仍然存在
        assert test_file.exists()
        assert test_file.read_text() == "测试内容"


@pytest.mark.memory
@pytest.mark.integration
class TestMemoryIntegration:
    """集成测试 - 验证 Memory 系统整体功能"""

    def test_full_memory_workflow(self, temp_directory: Path, monkeypatch):
        """测试完整的 memory 工作流"""
        # 创建临时目录结构
        memory_dir = temp_directory / "integration_memories"
        memory_dir.mkdir()

        # Mock 配置
        monkeypatch.setattr(
            Config,
            "get_memory_dir",
            staticmethod(lambda: str(memory_dir).replace("\\", "/") + "/")
        )

        # 步骤 1: 创建记忆文件
        user_info = memory_dir / "user_info.txt"
        user_info.write_text("姓名: 张三\n公司: ABC科技")

        preferences = memory_dir / "preferences.txt"
        preferences.write_text("语言: 中文\n主题: 浅色")

        # 步骤 2: 验证能扫描到文件
        memory_files = Config.get_memory_files()
        assert len(memory_files) == 2

        # 步骤 3: 创建对话历史
        history_file = Config.get_conversation_history_file("test_session")
        history_path = Path(history_file)

        # 模拟保存对话历史
        conversation_data = {
            "session_id": "test_session",
            "messages": [
                {"role": "user", "content": "你好"},
                {"role": "assistant", "content": "你好！有什么可以帮助你的？"}
            ]
        }
        history_path.parent.mkdir(parents=True, exist_ok=True)
        with open(history_path, "w", encoding="utf-8") as f:
            json.dump(conversation_data, f, ensure_ascii=False)

        # 步骤 4: 验证能读取对话历史
        assert history_path.exists()
        with open(history_path, "r", encoding="utf-8") as f:
            loaded_data = json.load(f)

        assert loaded_data["session_id"] == "test_session"
        assert len(loaded_data["messages"]) == 2

        # 步骤 5: 验证对话隔离
        default_history = Config.get_conversation_history_file()
        assert default_history != history_file


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
