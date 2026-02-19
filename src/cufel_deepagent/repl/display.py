"""
REPL 显示和日志管理

提供 Agent 执行过程的显示和日志记录功能
"""

import json
import sys
import time
import threading
from typing import Any
from datetime import datetime

from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

from cufel_deepagent.repl.colors import Colors, Icons, Formatters
from cufel_deepagent.repl.tool_display import (
    get_tool_description,
    format_tool_args,
    get_tool_log_details,
)


class LoadingIndicator:
    """加载指示器类"""

    def __init__(self, message: str = "正在处理") -> None:
        self.message: str = message
        self.is_running: bool = False
        self.thread: Any = None

    def _spin(self) -> None:
        """旋转动画"""
        spinner = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        i = 0
        while self.is_running:
            try:
                sys.stdout.write(f"\r{Colors.color(Colors.BRIGHT_CYAN, spinner[i])} {self.message}...")
                sys.stdout.flush()
                i = (i + 1) % len(spinner)
                time.sleep(0.05)
            except Exception:
                # 可能在停止过程中 stdout 已关闭
                break
        # spinner 停止后，回到行首并清除
        sys.stdout.write("\r" + " " * 60 + "\r")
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


class StepLogger:
    """记录每一步的执行日志"""

    def __init__(self) -> None:
        self.steps: list[dict[str, Any]] = []
        self.step_counter: int = 0

    def log_step(
        self, step_type: str, content: str, details: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """记录单步"""
        self.step_counter += 1
        step_record: dict[str, Any] = {
            "step_id": self.step_counter,
            "timestamp": datetime.now().isoformat(),
            "type": step_type,
            "content": content,
            "details": details or {},
        }
        self.steps.append(step_record)
        return step_record

    def print_summary(self) -> None:
        """打印执行总结"""
        # 过滤掉模型响应，只显示关键步骤
        important_steps = [s for s in self.steps if s["type"] not in ("模型响应",)]
        if not important_steps:
            return

        print()
        print(Formatters.header("执行步骤总结"))

        for step in important_steps:
            type_emoji = {
                "用户输入": Icons.USER,
                "工具调用": Icons.TOOL,
                "工具结果": Icons.SUCCESS,
                "SubAgent调用": Icons.AGENT,
                "SubAgent结果": Icons.SUCCESS,
                "Planning": Icons.INFO,
                "错误": Icons.ERROR,
            }.get(step["type"], Icons.INFO)

            content = step["content"][:60] + "..." if len(step["content"]) > 60 else step["content"]
            print(f"  {Colors.color(Colors.BRIGHT_CYAN, type_emoji)} [{step['type']}] {content}")

        print()
        print(f"总步骤: {len(important_steps)}")
        print()

    def export_json(self, filename: str = "repl_execution_log.json") -> str:
        """导出日志到 JSON 文件"""
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(self.steps, f, ensure_ascii=False, indent=2)
        return filename


class AgentDisplay:
    """管理 Agent 进度显示"""

    def __init__(
        self, logger: StepLogger | None = None, agent_name: str = "DeepAgent"
    ) -> None:
        self.printed_count: int = 0
        self.logger: StepLogger = logger if logger is not None else StepLogger()
        self.agent_name: str = agent_name

    def print_message(self, msg: Any) -> None:
        """打印消息并记录日志"""

        if isinstance(msg, HumanMessage):
            content = str(msg.content)
            print()
            print(Colors.color(Colors.BRIGHT_YELLOW, f"{Icons.USER} You:"))
            print(Colors.color(Colors.BRIGHT_WHITE, content))
            print()
            self.logger.log_step("用户输入", content[:100], {"content": content})

        elif isinstance(msg, AIMessage):
            content = msg.content
            if isinstance(content, list):
                text_parts = [
                    p.get("text", "")
                    for p in content
                    if isinstance(p, dict) and p.get("type") == "text"
                ]
                content = "\n".join(text_parts)

            # 转换为字符串
            content = str(content) if content else ""

            # 打印 Agent 响应
            print()
            print(Colors.color(Colors.BRIGHT_GREEN, f"{Icons.AGENT} {self.agent_name}:"))
            print(Formatters.SEPARATOR)
            if content and content.strip():
                print(content)
            print(Formatters.SEPARATOR)
            print()

            self.logger.log_step(
                "模型响应",
                content[:100] if content else "[无文本内容]",
                {"has_tool_calls": len(msg.tool_calls) > 0},
            )

            # 记录工具调用
            if msg.tool_calls:
                for tc in msg.tool_calls:
                    name = tc.get("name", "unknown")
                    args = tc.get("args", {})
                    tool_desc = get_tool_description(name)

                    if name == "task":
                        # SubAgent 调用
                        formatted = format_tool_args(name, args)
                        agent_id = formatted.get("agent_id", "writer-agent")
                        desc = formatted.get("description", "unknown")

                        print()
                        print(Colors.color(Colors.BRIGHT_CYAN, f"{Icons.AGENT} SubAgent ({agent_id})"))
                        print(Colors.color(Colors.BOLD, f"  任务: {desc}"))
                        log_details = get_tool_log_details(name, args)
                        self.logger.log_step("SubAgent调用", desc, log_details)
                    else:
                        # 其他工具调用
                        print()
                        print(Colors.color(Colors.BRIGHT_CYAN, f"{Icons.TOOL} 工具调用"))
                        print(Colors.color(Colors.BOLD, f"  {tool_desc}"))
                        formatted = format_tool_args(name, args)
                        for key, value in formatted.items():
                            print(f"   {key}: {value}")

                        log_details = get_tool_log_details(name, args)
                        self.logger.log_step(
                            "工具调用",
                            f"{name}: {formatted.get(list(formatted.keys())[0], '')}",
                            log_details,
                        )

        elif isinstance(msg, ToolMessage):
            name = getattr(msg, "name", "unknown")
            content = msg.content

            if name == "task":
                # 获取 task 的详细信息
                # 尝试从 tool_calls 获取被调用的 SubAgent 信息
                tool_calls = getattr(msg, 'tool_calls', []) or []
                subagent_info = ""
                if tool_calls:
                    for tc in tool_calls:
                        tc_name = tc.get('name', 'unknown') if isinstance(tc, dict) else getattr(tc, 'name', 'unknown')
                        if tc_name and tc_name != 'task':
                            subagent_info = f" (SubAgent: {tc_name})"
                            break

                # 处理内容
                if isinstance(content, str):
                    # 检查是否是错误信息
                    if "失败" in content or "错误" in content or "error" in content.lower() or "failed" in content.lower():
                        # 错误情况
                        preview = content[:200] if len(content) > 200 else content
                        print(f"{Formatters.error(f'[task] 失败{subagent_info}')}")
                        print(f"   错误信息: {preview}")
                        self.logger.log_step(
                            "SubAgent错误", "失败", {"tool_name": "task", "error": preview}
                        )
                    else:
                        # 成功情况
                        preview = content[:100] if len(content) > 100 else content
                        print(f"{Formatters.success(f'[task] 完成{subagent_info}')}")
                        if preview.strip():
                            print(f"   结果: {preview}")
                        self.logger.log_step(
                            "SubAgent结果", "完成", {"tool_name": "task", "preview": preview}
                        )
                else:
                    # 非字符串内容
                    preview = str(content)[:100]
                    print(f"{Formatters.success(f'[task] 完成{subagent_info}')}")
                    print(f"   结果: {preview}")
                    self.logger.log_step(
                        "SubAgent结果", "完成", {"tool_name": "task", "preview": preview}
                    )

            # ===== 文件系统工具结果 =====
            elif name == "write_file":
                print(f"{Formatters.success(f'[{name}] 完成')}")
                self.logger.log_step(
                    "工具结果",
                    "write_file 完成",
                    {"tool_name": "write_file", "success": True},
                )

            elif name == "read_file":
                content_str = str(content) if content else ""
                preview = content_str[:100] + ("..." if len(content_str) > 100 else "")
                print(f"{Formatters.success(f'[{name}] 完成')}")
                print(f"   预览: {preview}")
                self.logger.log_step(
                    "工具结果",
                    "read_file 完成",
                    {"tool_name": "read_file", "success": True, "preview": preview},
                )

            elif name == "ls":
                print(f"{Formatters.success(f'[{name}] 完成')}")
                self.logger.log_step(
                    "工具结果",
                    "ls 完成",
                    {"tool_name": "ls", "success": True, "result": content},
                )

            elif name == "mkdir":
                print(f"{Formatters.success(f'[{name}] 完成')}")
                print("   目录已创建")
                self.logger.log_step(
                    "工具结果", "mkdir 完成", {"tool_name": "mkdir", "success": True}
                )

            elif name == "glob":
                print(f"{Formatters.success(f'[{name}] 完成')}")
                self.logger.log_step(
                    "工具结果",
                    "glob 完成",
                    {"tool_name": "glob", "success": True, "result": content},
                )

            # 处理错误
            elif "error" in str(content).lower() or isinstance(content, Exception):
                error_msg = str(content)
                print(f"{Formatters.error(f'[{name}] 失败')}")
                error_text = error_msg[:100] + "..." if len(error_msg) > 100 else error_msg
                print(f"   错误: {error_text}")
                self.logger.log_step(
                    "错误",
                    f"{name} 失败",
                    {"tool_name": name, "error": str(content)[:200]},
                )

            # 正常结果 - 简化显示
            else:
                content_str = str(content) if content else ""
                print(f"{Formatters.success(f'[{name}] 完成')}")
                self.logger.log_step(
                    "工具结果",
                    name,
                    {"tool_name": name, "success": True},
                )


__all__ = ["StepLogger", "AgentDisplay"]
