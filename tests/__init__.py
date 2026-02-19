"""
DeepAgent 测试套件

包含以下测试模块：
- test_memory_system: 长期记忆系统测试
- test_skill_system: 技能系统测试
- test_tool_system: 工具系统测试
- test_mcp_system: MCP系统测试

运行所有测试:
    uv run pytest tests/ -v

运行特定模块:
    uv run pytest tests/test_memory_system.py -v

生成覆盖率报告:
    uv run pytest tests/ --cov=src/cufel_deepagent --cov-report=html
"""

__version__ = "1.0.0"
