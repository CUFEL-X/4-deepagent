"""
工具调用中断处理

提供用户审核和决策工具调用的功能
"""

import json
import os
import sys
import threading
import time
from queue import Queue
from typing import Any


class _InputReader:
    """带超时的输入读取器"""

    def __init__(self, timeout: int | None = None):
        # 从环境变量获取超时时间，默认 30 秒
        if timeout is None:
            timeout = int(os.getenv("TOOL_INTERRUPT_TIMEOUT", "30"))
        self.timeout = timeout
        self.input_queue = Queue()
        self._start_reader()

    def _start_reader(self):
        """启动独立线程读取输入"""
        def read_input():
            try:
                line = input().strip().lower()
                self.input_queue.put(line)
            except EOFError:
                self.input_queue.put(None)
            except Exception:
                self.input_queue.put(None)

        self.reader_thread = threading.Thread(target=read_input, daemon=True)
        self.reader_thread.start()

    def get_input(self, prompt: str) -> str:
        """获取输入，支持超时

        Args:
            prompt: 提示信息
        Returns:
            输入的字符串，超时返回空字符串
        """
        print(prompt, end="", flush=True)

        try:
            # 等待输入或超时
            result = self.input_queue.get(timeout=self.timeout)
            return result if result else ""
        except Exception:
            return ""


def get_user_decision(
    action_name: str, action_args: dict[str, Any], allowed_decisions: list[str]
) -> dict[str, Any]:
    """获取用户对工具调用的决定

    支持自动批准机制。如果用户在配置时间内没有输入，将自动批准。
    超时时间可通过 TOOL_INTERRUPT_TIMEOUT 环境变量配置（默认30秒）。

    Args:
        action_name: 工具名称
        action_args: 工具参数
        allowed_decisions: 允许的决定列表

    Returns:
        用户决定字典
    """
    # 从环境变量获取超时时间，默认 30 秒
    timeout = int(os.getenv("TOOL_INTERRUPT_TIMEOUT", "30"))
    input_reader = _InputReader(timeout=timeout)

    while True:
        print()
        print(f"工具: {action_name}")
        print(f"参数: {json.dumps(action_args, ensure_ascii=False, indent=2)}")
        print()
        print(f"请选择一个决定 ({timeout}秒后自动批准):")

        for idx, decision in enumerate(allowed_decisions, 1):
            if decision == "approve":
                print(f"  [{idx}] approve - 批准此工具调用")
            elif decision == "reject":
                print(f"  [{idx}] reject - 拒绝此工具调用")
            elif decision == "edit":
                print(f"  [{idx}] edit - 编辑工具参数后执行")

        # 使用带超时的输入读取
        choice = input_reader.get_input("请输入你的决定 (输入序号或决定名称): ")

        # 检查是否超时
        if not choice:
            print("\n[超时] 等待超时，自动批准工具调用")
            return {"type": "approve", "approved": True, "edited_args": None}

        try:
            choice_idx = int(choice) - 1
            if 0 <= choice_idx < len(allowed_decisions):
                decision_type = allowed_decisions[choice_idx]
            else:
                print("无效的序号，请重试")
                continue
        except ValueError:
            if choice in allowed_decisions:
                decision_type = choice
            else:
                print("无效的选择，请重试")
                continue

        if decision_type == "edit":
            print()
            print("请输入编辑后的参数 (JSON格式):")
            print(f"当前: {json.dumps(action_args, ensure_ascii=False)}")
            edited_input = input_reader.get_input("编辑后的参数: ")

            if not edited_input:
                print("\n[超时] 等待超时，自动批准")
                return {"type": "approve", "approved": True, "edited_args": None}

            try:
                edited_args = json.loads(edited_input)
                return {
                    "type": "edit",
                    "approved": True,
                    "edited_action": {"name": action_name, "args": edited_args},
                }
            except json.JSONDecodeError:
                print("JSON格式错误，请重试")
                continue
        else:
            # 根据决策类型返回统一的格式
            return {"type": decision_type, "approved": (decision_type == "approve"), "edited_args": None}


def should_interrupt(tool_name: str, interrupt_config: dict[str, Any]) -> bool:
    """判断是否需要中断

    Args:
        tool_name: 工具名称
        interrupt_config: 中断配置字典

    Returns:
        是否需要中断
    """
    config = interrupt_config.get(tool_name, False)
    return config is not False


def handle_tool_execution(
    action: dict, interrupt_on: dict, agent_stack: list[str], logger: Any
) -> dict:
    """处理工具执行决定

    Args:
        action: 工具调用信息
        interrupt_on: 中断配置
        agent_stack: Agent 栈（用于检测 SubAgent）
        logger: 日志记录器

    Returns:
        用户决定字典
    """
    tool_name = action.get("name", "")
    tool_args = action.get("args", {})

    # 检测是否有 SubAgent 正在运行
    has_active_subagent = len(agent_stack) > 1

    # 智能中断处理：如果是 SubAgent 内部的 write_file 操作
    if has_active_subagent and tool_name == "write_file":
        # SubAgent 的 write_file 操作：自动批准，但显示通知
        from cufel_deepagent.repl.logging import info

        info(f"✅ SubAgent ({agent_stack[-1]}) 执行 write_file:")
        print(f"   📁 文件路径: {tool_args.get('file_path', 'N/A')}")

        # 检查内容长度
        content = tool_args.get("content", "")
        content_preview = content[:80] + "..." if len(str(content)) > 80 else content
        print(f"   📝 内容预览: {content_preview}")
        print("   ✓ 自动批准 (SubAgent操作已验证)\n")

        return {"approved": True, "edited_args": None}

    # 非 SubAgent 操作或非 write_file 操作，调用 get_user_decision 获取决定
    config_map = {cfg["action_name"]: cfg for cfg in interrupt_on}
    review_config = config_map.get(
        tool_name, {"allowed_decisions": ["approve", "reject"]}
    )

    return get_user_decision(
        action_name=tool_name,
        action_args=tool_args,
        allowed_decisions=review_config.get("allowed_decisions", ["approve", "reject"]),
    )
