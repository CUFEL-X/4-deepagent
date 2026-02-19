#!/usr/bin/env python3
"""
DeepAgent 测试运行脚本

提供便捷的测试批量运行功能

用法：
    # 运行所有测试
    uv run run_tests.py

    # 运行特定模块
    uv run run_tests.py memory
    uv run run_tests.py skill
    uv run run_tests.py tool
    uv run run_tests.py mcp

    # 运行带覆盖率报告
    uv run run_tests.py --cov

    # 生成 HTML 报告
    uv run run_tests.py --html

    # 并行运行测试
    uv run run_tests.py --parallel
"""

import sys
import subprocess
import argparse
from pathlib import Path


def get_project_root() -> Path:
    """获取项目根目录"""
    return Path(__file__).parent


def run_command(cmd: list[str], description: str) -> int:
    """运行命令并返回退出码"""
    print(f"\n{'='*60}")
    print(f"运行: {description}")
    print(f"命令: {' '.join(cmd)}")
    print('='*60)

    try:
        result = subprocess.run(
            cmd,
            cwd=get_project_root(),
            check=False,
        )
        return result.returncode
    except Exception as e:
        print(f"错误: {e}")
        return 1


def run_all_tests(cov: bool = False, html: bool = False, parallel: bool = False) -> int:
    """运行所有测试"""
    cmd = ["python", "-m", "pytest", "tests/", "-v"]

    if cov:
        cmd.extend(["--cov=src/cufel_deepagent", "--cov-report=term-missing"])

    if html:
        cmd.extend(["--html=tests/report.html", "--self-contained-html"])

    if parallel:
        cmd.extend(["-n", "auto"])

    return run_command(cmd, "所有测试")


def run_memory_tests() -> int:
    """运行 Memory 系统测试"""
    return run_command(
        ["python", "-m", "pytest", "tests/test_memory_system.py", "-v"],
        "Memory 系统测试"
    )


def run_skill_tests() -> int:
    """运行 Skill 系统测试"""
    return run_command(
        ["python", "-m", "pytest", "tests/test_skill_system.py", "-v"],
        "Skill 系统测试"
    )


def run_tool_tests() -> int:
    """运行 Tool 系统测试"""
    return run_command(
        ["python", "-m", "pytest", "tests/test_tool_system.py", "-v"],
        "Tool 系统测试"
    )


def run_mcp_tests() -> int:
    """运行 MCP 系统测试"""
    return run_command(
        ["python", "-m", "pytest", "tests/test_mcp_system.py", "-v"],
        "MCP 系统测试"
    )


def run_integration_tests() -> int:
    """运行集成测试"""
    return run_command(
        ["python", "-m", "pytest", "tests/", "-v", "-m", "integration"],
        "集成测试"
    )


def run_unit_tests() -> int:
    """运行单元测试"""
    return run_command(
        ["python", "-m", "pytest", "tests/", "-v", "-m", "unit"],
        "单元测试"
    )


def generate_coverage_report() -> int:
    """生成覆盖率报告"""
    # 先运行测试收集覆盖率数据
    cmd1 = [
        "python", "-m", "pytest", "tests/",
        "--cov=src/cufel_deepagent",
        "--cov-report=html:tests/coverage_html",
        "--cov-report=term-missing"
    ]

    ret = run_command(cmd1, "生成覆盖率报告")

    if ret == 0:
        print(f"\n覆盖率报告已生成: {get_project_root() / 'tests' / 'coverage_html' / 'index.html'}")

    return ret


def main():
    parser = argparse.ArgumentParser(
        description="DeepAgent 测试运行脚本",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 运行所有测试
  uv run run_tests.py

  # 运行特定模块
  uv run run_tests.py memory
  uv run run_tests.py skill

  # 运行单元测试
  uv run run_tests.py --unit

  # 生成覆盖率报告
  uv run run_tests.py --cov
        """
    )

    parser.add_argument(
        "module",
        nargs="?",
        choices=["memory", "skill", "tool", "mcp", "all"],
        default="all",
        help="要运行的测试模块 (默认: all)"
    )

    parser.add_argument(
        "--cov",
        action="store_true",
        help="生成覆盖率报告"
    )

    parser.add_argument(
        "--html",
        action="store_true",
        help="生成 HTML 测试报告"
    )

    parser.add_argument(
        "--parallel",
        action="store_true",
        help="并行运行测试"
    )

    parser.add_argument(
        "--unit",
        action="store_true",
        help="只运行单元测试"
    )

    parser.add_argument(
        "--integration",
        action="store_true",
        help="只运行集成测试"
    )

    args = parser.parse_args()

    # 根据参数运行相应测试
    if args.unit:
        exit_code = run_unit_tests()
    elif args.integration:
        exit_code = run_integration_tests()
    elif args.cov and args.module == "all":
        exit_code = generate_coverage_report()
    elif args.module == "memory":
        exit_code = run_memory_tests()
    elif args.module == "skill":
        exit_code = run_skill_tests()
    elif args.module == "tool":
        exit_code = run_tool_tests()
    elif args.module == "mcp":
        exit_code = run_mcp_tests()
    else:  # all
        exit_code = run_all_tests(
            cov=args.cov,
            html=args.html,
            parallel=args.parallel
        )

    # 返回适当的退出码
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
