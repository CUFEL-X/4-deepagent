"""
交互式模式

提供交互式 REPL 界面和单次对话功能
"""

import sys
import time
import threading
from typing import Any
from langchain_core.runnables.config import RunnableConfig

from cufel_deepagent.core.agent import setup_agent
from cufel_deepagent.repl.processor import process_stream
from cufel_deepagent.repl.logging import header
from cufel_deepagent.repl.colors import Colors, Icons
from cufel_deepagent.utils import has_conversation_history


class LoadingIndicator:
    """加载指示器类"""

    def __init__(self, message: str = "正在处理") -> None:
        self.message: str = message
        self.is_running: bool = False
        self.thread: Any = None

    def _spin(self) -> None:
        """旋转动画"""
        spinner = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        tip = "长时间无响应建议回车↩︎刷新状态或Ctrl+C退出重连"
        tip_colored = Colors.color(Colors.YELLOW, f"[{tip}]")
        i = 0
        while self.is_running:
            try:
                # 使用\r回到行首，清除整行再显示新内容
                sys.stdout.write(f"\r{Colors.color(Colors.BRIGHT_CYAN, spinner[i])} {self.message}... {tip_colored}")
                sys.stdout.flush()
                i = (i + 1) % len(spinner)
                time.sleep(0.05)
            except Exception:
                # 可能在停止过程中 stdout 已关闭
                break
        # spinner 停止后，回到行首并清除
        sys.stdout.write("\r" + " " * 100 + "\r")
        sys.stdout.flush()

    def start(self) -> None:
        """开始加载动画"""
        self.is_running = True
        self.thread = threading.Thread(target=self._spin, daemon=True)
        self.thread.start()

    def stop(self) -> None:
        """停止加载动画"""
        self.is_running = False
        if self.thread:
            self.thread.join()

    def __enter__(self) -> "LoadingIndicator":
        """支持 with 语句"""
        self.start()
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """退出 with 语句"""
        self.stop()


def show_loading(message: str = "正在思考") -> LoadingIndicator:
    """显示加载动画的便捷函数

    Args:
        message: 要显示的消息

    Returns:
        LoadingIndicator 实例

    Usage:
        with show_loading("正在处理"):
            # 你的代码
            pass
    """
    return LoadingIndicator(message)


def run_single_chat(
    prompt: str, debug: bool = False, conversation_name: str | None = None
) -> None:
    """运行单次 agent 对话

    Args:
        prompt: 用户提示词
        debug: 是否显示调试信息
        conversation_name: 对话名称，用于隔离不同对话的历史
    """
    header("Deep Agent 单次交互")
    print(f"提示词: {prompt}")
    if conversation_name:
        print(f"对话名称: {conversation_name}")
    print()

    agent = setup_agent(conversation_name=conversation_name)
    config: RunnableConfig = {
        "configurable": {"thread_id": f"single-chat-{conversation_name or 'default'}"}
    }

    input_data = {"messages": [("user", prompt)]}
    process_stream(
        agent, input_data, config, debug=debug, conversation_name=conversation_name
    )


def run_interactive_mode(
    debug: bool = False, conversation_name: str | None = None
) -> None:
    """Run agent in interactive REPL mode for multi-turn conversations.

    Args:
        debug: 是否显示调试信息 (节点执行情况)
        conversation_name: 对话名称，用于隔离不同对话的历史
    """
    # 先初始化 agent（会触发日志输出）
    agent = setup_agent(conversation_name=conversation_name)

    # 再打印 header 和提示信息
    from cufel_deepagent.config import Config

    header("Deep Agent 交互模式" + (" (DEBUG)" if debug else ""))

    # 显示对话历史文件位置（相对路径）
    import os
    history_file = Config.get_conversation_history_file(conversation_name)
    try:
        # 转换为相对路径
        rel_path = os.path.relpath(history_file, start=os.getcwd())
        print(f"{Colors.color(Colors.BRIGHT_WHITE, '对话记录:')} {rel_path}")
    except ValueError:
        # 某些系统可能不支持相对路径计算，回退到绝对路径
        print(f"{Colors.color(Colors.BRIGHT_WHITE, '对话记录:')} {history_file}")

    print()
    print(f"{Colors.color(Colors.BRIGHT_YELLOW, '提示:')} 输入 {Colors.color(Colors.BRIGHT_WHITE, 'exit/quit')} 退出，{Colors.color(Colors.BRIGHT_WHITE, 'help')} 查看帮助")
    if debug:
        print(f"         输入 {Colors.color(Colors.BRIGHT_WHITE, 'node')} 切换节点显示")
    if conversation_name:
        print(f"对话名称: {conversation_name}")
    print()

    # 首次使用时显示提示
    if not has_conversation_history(conversation_name):
        print(f"{Colors.color(Colors.BRIGHT_CYAN, Icons.INFO)} {Colors.color(Colors.BRIGHT_WHITE, '提示：')} 可要求 DeepAgent 进行自我介绍或者直接询问其能力、工具、技能以得知目前Agent状态")
        print()

    config: RunnableConfig = {
        "configurable": {"thread_id": f"interactive-{conversation_name or 'default'}"}
    }
    show_debug = debug
    conversation_history = []  # 初始化为空列表，由 agent 的 memory 参数自动读取历史

    print()

    while True:
        try:
            user_input = input(f"{Colors.color(Colors.BRIGHT_YELLOW, 'You:')} ").strip()

            if user_input.lower() in ["exit", "quit", "q"]:
                # 在退出时保存对话历史
                if conversation_history:
                    from cufel_deepagent.utils import save_conversation_history

                    try:
                        save_conversation_history(
                            conversation_history, conversation_name
                        )
                        print(f"{Colors.color(Colors.BRIGHT_GREEN, '✓')} 对话历史已保存")
                    except Exception as e:
                        print(f"{Colors.color(Colors.BRIGHT_YELLOW, '⚠')} 保存对话历史失败: {str(e)[:50]}...")
                print(f"{Colors.color(Colors.BRIGHT_WHITE, '再见！')}")
                break

            if user_input.lower() == "help":
                print()
                print(f"{Colors.color(Colors.BRIGHT_CYAN, '可用命令:')}")
                print(f"  {Colors.color(Colors.BRIGHT_WHITE, 'help')}          - 显示此帮助信息")
                print(f"  {Colors.color(Colors.BRIGHT_WHITE, 'exit/quit/q')}   - 退出交互模式")
                print(f"  {Colors.color(Colors.BRIGHT_WHITE, 'node')}          - 切换节点显示 (debug模式)")
                print()
                print(f"{Colors.color(Colors.BRIGHT_CYAN, '快捷键:')}")
                print(f"  {Colors.color(Colors.BRIGHT_WHITE, '上下箭头')} - 浏览历史输入")
                print(f"  {Colors.color(Colors.BRIGHT_WHITE, 'Ctrl+C')}   - 取消当前输入")
                print()
                continue

            if user_input.lower() == "node":
                show_debug = not show_debug
                print(f"{Colors.color(Colors.BRIGHT_WHITE, '节点显示:')} {'开启' if show_debug else '关闭'}")
                continue

            if not user_input:
                continue

            print()

            input_data = {"messages": [("user", user_input)]}

            # 显示加载指示器（禁用自动保存，在退出时统一保存）
            with show_loading("正在思考"):
                turn_count, conversation_history = process_stream(
                    agent,
                    input_data,
                    config,
                    debug=show_debug,
                    conversation_history=conversation_history,
                    conversation_name=conversation_name,
                    auto_save=False,
                )

            print()

        except KeyboardInterrupt:
            # Ctrl+C 中断时也保存历史
            if conversation_history:
                from cufel_deepagent.utils import save_conversation_history

                try:
                    save_conversation_history(conversation_history, conversation_name)
                    print(f"{Colors.color(Colors.BRIGHT_GREEN, '✓')} 对话历史已保存")
                except Exception as e:
                    print(f"{Colors.color(Colors.BRIGHT_YELLOW, '⚠')} 保存对话历史失败: {str(e)[:50]}...")
            print(f"\n{Colors.color(Colors.BRIGHT_WHITE, '被中断')}")
            continue
        except EOFError:
            print(f"\n{Colors.color(Colors.BRIGHT_WHITE, '再见！')}")
            break


__all__ = ["run_interactive_mode", "run_single_chat"]
