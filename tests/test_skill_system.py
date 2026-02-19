"""
Skill 系统单元测试

测试内容：
1. Skill 目录结构验证
2. SKILL.md 文件格式解析
3. Skill 元数据验证（YAML frontmatter）
4. Skill 文件内容读取

运行：
    uv run pytest tests/test_skill_system.py -v
"""

import os
import tempfile
import shutil
from pathlib import Path

import pytest
import yaml

from cufel_deepagent.config import Config


@pytest.mark.skill
@pytest.mark.unit
class TestSkillDirectoryStructure:
    """测试 Skill 目录结构"""

    def test_skills_dir_retrieval_basic(self, project_root_dir: Path):
        """测试基本的 skills 目录获取"""
        skills_dir = Config.get_skills_dir()

        assert skills_dir is not None
        assert isinstance(skills_dir, str)
        assert len(skills_dir) > 0
        assert skills_dir.endswith("/")

    def test_skills_dir_contains_skills(self, project_root_dir: Path):
        """验证 skills 目录路径包含 'skills'"""
        skills_dir = Config.get_skills_dir()

        assert "skills" in skills_dir.lower()

    def test_skills_dir_is_absolute_path(self, project_root_dir: Path):
        """验证 skills 目录是绝对路径"""
        skills_dir = Config.get_skills_dir()
        path_obj = Path(skills_dir)

        assert path_obj.is_absolute()

    def test_skills_directory_exists(self, project_root_dir: Path):
        """验证 skills 目录实际存在"""
        skills_dir = Config.get_skills_dir()
        path_obj = Path(skills_dir)

        assert path_obj.exists()
        assert path_obj.is_dir()


@pytest.mark.skill
@pytest.mark.unit
class TestSkillFileParsing:
    """测试 Skill 文件解析"""

    def test_skill_file_with_valid_frontmatter(self, temp_directory: Path):
        """测试解析有效的 YAML frontmatter"""
        skill_dir = temp_directory / "test-skill"
        skill_dir.mkdir()
        skill_file = skill_dir / "SKILL.md"

        content = """---
name: test-skill
description: 这是一个测试技能
---

# 测试技能

## 说明
这是技能的内容。
"""
        skill_file.write_text(content, encoding="utf-8")

        # 读取并解析文件
        file_content = skill_file.read_text(encoding="utf-8")

        # 分离 frontmatter 和 markdown
        if file_content.startswith("---"):
            parts = file_content.split("---", 2)
            if len(parts) >= 3:
                frontmatter = yaml.safe_load(parts[1])
                markdown = parts[2].strip()

                # 验证 frontmatter
                assert frontmatter["name"] == "test-skill"
                assert frontmatter["description"] == "这是一个测试技能"

                # 验证 markdown 内容
                assert "# 测试技能" in markdown
                assert "## 说明" in markdown

    def test_skill_file_without_frontmatter(self, temp_directory: Path):
        """测试无 frontmatter 的技能文件"""
        skill_dir = temp_directory / "plain-skill"
        skill_dir.mkdir()
        skill_file = skill_dir / "SKILL.md"

        content = """# 简单技能

这个技能文件没有 YAML frontmatter。
"""
        skill_file.write_text(content, encoding="utf-8")

        file_content = skill_file.read_text(encoding="utf-8")

        # 验证不以 --- 开头
        assert not file_content.startswith("---") or "name:" not in file_content.split("\n")[0]

        # 验证内容可读取
        assert "# 简单技能" in file_content

    def test_skill_file_with_complex_frontmatter(self, temp_directory: Path):
        """测试复杂 frontmatter 解析"""
        skill_dir = temp_directory / "complex-skill"
        skill_dir.mkdir()
        skill_file = skill_dir / "SKILL.md"

        content = """---
name: complex-skill
description: 复杂技能测试
version: 1.0.0
author: Test Author
tags:
  - test
  - complex
  - skill
dependencies:
  - tool1
  - tool2
---

# 复杂技能

内容。
"""
        skill_file.write_text(content, encoding="utf-8")

        # 解析
        file_content = skill_file.read_text(encoding="utf-8")
        parts = file_content.split("---", 2)
        frontmatter = yaml.safe_load(parts[1])

        # 验证复杂字段
        assert frontmatter["name"] == "complex-skill"
        assert frontmatter["version"] == "1.0.0"
        assert frontmatter["author"] == "Test Author"
        assert isinstance(frontmatter["tags"], list)
        assert len(frontmatter["tags"]) == 3
        assert isinstance(frontmatter["dependencies"], list)

    def test_skill_file_markdown_content(self, temp_directory: Path):
        """测试 Skill 文件 Markdown 内容"""
        skill_dir = temp_directory / "markdown-skill"
        skill_dir.mkdir()
        skill_file = skill_dir / "SKILL.md"

        content = """---
name: markdown-skill
description: Markdown 格式测试
---

# 一级标题

## 二级标题

### 三级标题

**粗体文本**

*斜体文本*

- 列表项 1
- 列表项 2
- 列表项 3

1. 有序列表 1
2. 有序列表 2

```python
# 代码块
print("hello")
```

> 引用文本
"""
        skill_file.write_text(content, encoding="utf-8")

        file_content = skill_file.read_text(encoding="utf-8")
        parts = file_content.split("---", 2)
        markdown = parts[2].strip()

        # 验证 Markdown 元素
        assert "# 一级标题" in markdown
        assert "## 二级标题" in markdown
        assert "### 三级标题" in markdown
        assert "**粗体文本**" in markdown
        assert "*斜体文本*" in markdown
        assert "- 列表项 1" in markdown
        assert "1. 有序列表 1" in markdown
        assert "```python" in markdown
        assert "> 引用文本" in markdown


@pytest.mark.skill
@pytest.mark.unit
class TestSkillMetadataValidation:
    """测试 Skill 元数据验证"""

    def test_skill_name_validation(self, temp_directory: Path):
        """测试技能名称验证"""
        # 测试有效名称
        valid_names = [
            "test-skill",
            "analyze-company",
            "write_blog_post",
            "skill123",
        ]

        for name in valid_names:
            skill_dir = temp_directory / name
            skill_dir.mkdir()
            skill_file = skill_dir / "SKILL.md"

            content = f"""---
name: {name}
description: 测试技能
---

# 技能内容
"""
            skill_file.write_text(content, encoding="utf-8")

            # 读取并验证
            file_content = skill_file.read_text(encoding="utf-8")
            if file_content.startswith("---"):
                parts = file_content.split("---", 2)
                frontmatter = yaml.safe_load(parts[1])
                assert frontmatter["name"] == name
                assert frontmatter["name"]  # 验证不为空

    def test_skill_description_validation(self, temp_directory: Path):
        """测试技能描述验证"""
        skill_dir = temp_directory / "desc-test"
        skill_dir.mkdir()
        skill_file = skill_dir / "SKILL.md"

        description = "这是一个非常详细的技能描述，用于测试描述字段是否能正确解析和存储。"

        content = f"""---
name: desc-test
description: {description}
---

# 技能
"""
        skill_file.write_text(content, encoding="utf-8")

        file_content = skill_file.read_text(encoding="utf-8")
        parts = file_content.split("---", 2)
        frontmatter = yaml.safe_load(parts[1])

        # 验证描述不为空且内容正确
        assert frontmatter["description"]
        assert len(frontmatter["description"]) > 0
        assert "详细的技能描述" in frontmatter["description"]

    def test_skill_required_fields(self, temp_directory: Path):
        """测试必需字段验证"""
        # 测试缺少 name
        skill_dir = temp_directory / "no-name"
        skill_dir.mkdir()
        skill_file = skill_dir / "SKILL.md"

        content_no_name = """---
description: 缺少 name 字段
---

# 技能
"""
        skill_file.write_text(content_no_name, encoding="utf-8")

        file_content = skill_file.read_text(encoding="utf-8")
        parts = file_content.split("---", 2)
        frontmatter = yaml.safe_load(parts[1])

        # name 字段应该缺失或为 None
        assert "name" not in frontmatter or frontmatter.get("name") is None

        # 测试缺少 description
        skill_dir2 = temp_directory / "no-desc"
        skill_dir2.mkdir()
        skill_file2 = skill_dir2 / "SKILL.md"

        content_no_desc = """---
name: no-desc
---

# 技能
"""
        skill_file2.write_text(content_no_desc, encoding="utf-8")

        file_content2 = skill_file2.read_text(encoding="utf-8")
        parts2 = file_content2.split("---", 2)
        frontmatter2 = yaml.safe_load(parts2[1])

        # description 字段应该缺失
        assert "description" not in frontmatter2

    def test_skill_name_format(self, temp_directory: Path):
        """测试技能名称格式规范"""
        # 测试各种命名格式
        test_cases = [
            ("lowercase-skill", True),
            ("mixedCase-skill", True),
            ("skill-with-numbers-123", True),
            ("skill_with_underscores", True),
            ("skill.with.dots", True),
        ]

        for name, should_work in test_cases:
            skill_dir = temp_directory / f"format-test-{name}"
            skill_dir.mkdir()
            skill_file = skill_dir / "SKILL.md"

            content = f"""---
name: {name}
description: 格式测试
---

# 技能
"""
            skill_file.write_text(content, encoding="utf-8")

            # 解析并验证
            file_content = skill_file.read_text(encoding="utf-8")
            parts = file_content.split("---", 2)
            frontmatter = yaml.safe_load(parts[1])

            if should_work:
                assert frontmatter["name"] == name


@pytest.mark.skill
@pytest.mark.unit
class TestSkillDiscovery:
    """测试 Skill 发现功能"""

    def test_scan_skills_directory(self, temp_directory: Path, monkeypatch):
        """测试扫描 skills 目录"""
        skills_dir = temp_directory / "skills"
        skills_dir.mkdir()

        # 创建多个技能
        skill_names = ["skill-a", "skill-b", "skill-c"]
        for name in skill_names:
            skill_subdir = skills_dir / name
            skill_subdir.mkdir()
            skill_file = skill_subdir / "SKILL.md"
            content = f"""---
name: {name}
description: Skill {name}
---

# {name}
"""
            skill_file.write_text(content, encoding="utf-8")

        # 验证目录结构
        found_skills = []
        for item in skills_dir.iterdir():
            if item.is_dir() and (item / "SKILL.md").exists():
                found_skills.append(item.name)

        assert len(found_skills) == 3
        for name in skill_names:
            assert name in found_skills

    def test_skill_subdirectory_structure(self, temp_directory: Path):
        """测试技能子目录结构"""
        skills_dir = temp_directory / "skills"
        skills_dir.mkdir()

        # 创建带额外文件和子目录的技能
        skill_dir = skills_dir / "complete-skill"
        skill_dir.mkdir()

        # 创建 SKILL.md
        (skill_dir / "SKILL.md").write_text("""---
name: complete-skill
description: 完整技能结构
---

# 完整技能
""", encoding="utf-8")

        # 创建 scripts 目录
        scripts_dir = skill_dir / "scripts"
        scripts_dir.mkdir()
        (scripts_dir / "setup.py").write_text("# 设置脚本")

        # 创建 references 目录
        refs_dir = skill_dir / "references"
        refs_dir.mkdir()
        (refs_dir / "guide.md").write_text("# 参考指南")

        # 验证结构
        assert (skill_dir / "SKILL.md").exists()
        assert (skill_dir / "scripts" / "setup.py").exists()
        assert (skill_dir / "references" / "guide.md").exists()

    def test_skip_invalid_skill_directories(self, temp_directory: Path):
        """测试跳过无效的技能目录"""
        skills_dir = temp_directory / "skills"
        skills_dir.mkdir()

        # 有效技能
        valid_skill = skills_dir / "valid-skill"
        valid_skill.mkdir()
        (valid_skill / "SKILL.md").write_text("---\nname: valid-skill\n---\n")

        # 无效技能（缺少 SKILL.md）
        invalid_skill = skills_dir / "invalid-skill"
        invalid_skill.mkdir()
        (invalid_skill / "readme.txt").write_text("这不是 SKILL.md")

        # 扫描并验证
        valid_skills = []
        for item in skills_dir.iterdir():
            if item.is_dir() and (item / "SKILL.md").exists():
                valid_skills.append(item.name)

        assert "valid-skill" in valid_skills
        assert "invalid-skill" not in valid_skills


@pytest.mark.skill
@pytest.mark.integration
class TestSkillIntegration:
    """集成测试 - 验证真实 Skill 文件"""

    def test_real_skills_exist(self, project_root_dir: Path):
        """测试真实的 skills 目录中至少有一些技能"""
        skills_dir = project_root_dir / "skills"

        if not skills_dir.exists():
            pytest.skip("skills 目录不存在")

        # 获取所有技能目录
        skill_dirs = [d for d in skills_dir.iterdir() if d.is_dir()]

        # 验证至少有一些技能（如果存在）
        if skill_dirs:
            for skill_dir in skill_dirs:
                skill_file = skill_dir / "SKILL.md"
                assert skill_file.exists(), f"技能 {skill_dir.name} 缺少 SKILL.md 文件"

                # 尝试解析
                content = skill_file.read_text(encoding="utf-8")
                if content.startswith("---"):
                    try:
                        parts = content.split("---", 2)
                        if len(parts) >= 2:
                            frontmatter = yaml.safe_load(parts[1])
                            assert "name" in frontmatter, f"技能 {skill_dir.name} 缺少 name 字段"
                            assert "description" in frontmatter, f"技能 {skill_dir.name} 缺少 description 字段"
                    except yaml.YAMLError as e:
                        pytest.fail(f"技能 {skill_dir.name} 的 YAML frontmatter 解析失败: {e}")

    def test_specific_skills_parsing(self, project_root_dir: Path):
        """测试特定技能的解析（如果存在）"""
        skills_dir = project_root_dir / "skills"

        if not skills_dir.exists():
            pytest.skip("skills 目录不存在")

        # 检查一些已知的技能
        known_skills = ["analyze-company", "write-memory", "write-blog-with-image"]

        for skill_name in known_skills:
            skill_dir = skills_dir / skill_name
            if skill_dir.exists():
                skill_file = skill_dir / "SKILL.md"
                assert skill_file.exists()

                content = skill_file.read_text(encoding="utf-8")
                assert content.startswith("---")

                # 解析 frontmatter
                parts = content.split("---", 2)
                frontmatter = yaml.safe_load(parts[1])

                assert frontmatter.get("name") == skill_name
                assert frontmatter.get("description")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
