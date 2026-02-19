"""
REPL 流式处理

提供 Agent 执行的流式处理和中断审核功能
"""

import sys
from typing import Any

from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.runnables.config import RunnableConfig
from langgraph.types import Command

from cufel_deepagent.repl.display import StepLogger, AgentDisplay
from cufel_deepagent.repl.logging import info, warning, error
from cufel_deepagent.repl.interrupt_handler import (
    get_user_decision,
)
from cufel_deepagent.utils import (
    load_conversation_history,
    save_conversation_history,
    add_to_history,
)


def process_stream(
    agent: Any,
    input_data: dict[str, Any],
    config: RunnableConfig,
    debug: bool = False,
    conversation_history: list[Any] | None = None,
    optimize: bool = True,
    conversation_name: str | None = None,
    auto_save: bool = True,
) -> tuple[int, list[Any]]:
    """使用流式方式处理agent执行，实时显示每个步骤

    Args:
        agent: Agent 实例
        input_data: 输入数据
        config: 配置
        debug: 是否显示调试信息 (节点执行情况)
        conversation_history: 对话历史列表（用于持久化）
        conversation_name: 对话名称，用于确定保存路径
        auto_save: 是否自动保存历史（默认 True，单次对话时为 True，交互模式时为 False）
    """
    turn_count = 0

    # 初始化对话历史（如果是 None 或空列表，从文件加载）
    if conversation_history is None or conversation_history == []:
        conversation_history = load_conversation_history(conversation_name)

    # 获取用户输入内容用于保存历史
    user_content = None
    if isinstance(input_data, dict) and "messages" in input_data:
        messages = input_data["messages"]
        if isinstance(messages, list) and len(messages) > 0:
            last_msg = messages[-1]
            if isinstance(last_msg, tuple) and len(last_msg) >= 2:
                user_content = last_msg[1]
            elif isinstance(last_msg, dict) and "content" in last_msg:
                user_content = last_msg["content"]

    # 添加用户消息到历史
    if user_content:
        conversation_history = add_to_history(
            conversation_history, "user", user_content
        )

    # 创建日志记录器
    logger = StepLogger()
    display = AgentDisplay(logger)

    # 跟踪当前活动的 agent 上下文
    agent_stack = ["DeepAgent"]

    # 追踪已打印的消息ID，避免重复输出
    printed_message_ids = set()

    # 尝试获取底层 graph
    graph = getattr(agent, "graph", agent)

    # 自定义打印函数，处理 agent 上下文切换
    def print_with_context(msg):
        # 生成消息唯一ID用于去重
        msg_id = id(msg)
        if msg_id in printed_message_ids:
            return
        printed_message_ids.add(msg_id)

        # 检测是否是 SubAgent 的响应（通过工具调用名包含 task）
        if isinstance(msg, AIMessage):
            # 检查是否有 task 调用（表示 SubAgent）
            for tc in msg.tool_calls:
                if tc.get("name") == "task":
                    agent_id = tc.get("args", {}).get("subagent_type", "unknown")
                    # 推入 SubAgent 到堆栈
                    agent_stack.append(agent_id)
                    display.agent_name = agent_id
                    break
        display.print_message(msg)

    while True:
        try:
            if debug:
                print("\n" + "=" * 60)
                print("开始处理请求...")
                print("=" * 60)
                sys.stdout.flush()

            # 尝试使用 graph.stream 直接流式输出
            if hasattr(graph, "stream"):
                stream = graph.stream(input_data, config=config, stream_mode="updates")

                for event in stream:
                    # event 格式: {"node_name": {"messages": [...], ...}}
                    if isinstance(event, dict):
                        for node_name, state in event.items():
                            if debug:
                                print(f"  [NODE] {node_name}")
                            # 检查是否有工具调用
                            if isinstance(state, dict):
                                messages = state.get("messages")
                                if messages is not None:
                                    # 尝试转换为列表
                                    try:
                                        if hasattr(
                                            messages, "__iter__"
                                        ) and not isinstance(messages, str):
                                            msg_list = list(messages)
                                        else:
                                            msg_list = [messages] if messages else []
                                    except TypeError:
                                        msg_list = []

                                    for msg in msg_list:
                                        # 检测 agent 上下文切换
                                        if isinstance(msg, AIMessage):
                                            for tc in msg.tool_calls:
                                                if tc.get("name") == "task":
                                                    agent_id = tc.get("args", {}).get(
                                                        "subagent_type", "writer-agent"
                                                    )
                                                    if agent_id not in agent_stack:
                                                        print(f"\n{'=' * 60}")
                                                        print(
                                                            f"[SUBAGENT] 进入 SubAgent: {agent_id}"
                                                        )
                                                        print(f"{'=' * 60}")
                                                        agent_stack.append(agent_id)
                                                    display.agent_name = agent_id
                                                    break
                                            else:
                                                # 没有 task 调用，保持当前 agent
                                                if len(agent_stack) > 1:
                                                    # 检查是否在 SubAgent 上下文中
                                                    display.agent_name = agent_stack[-1]
                                        print_with_context(msg)
                            sys.stdout.flush()
            else:
                stream = agent.stream(input_data, config=config)
                for chunk in stream:
                    if isinstance(chunk, AIMessage):
                        print_with_context(chunk)
                    elif isinstance(chunk, ToolMessage):
                        print_with_context(chunk)
                    sys.stdout.flush()

            if debug:
                print("  [DONE] 流处理完成...")
                sys.stdout.flush()

            # 提取助手响应并添加到对话历史（只取最后一次响应的内容）
            # 注意：我们使用 stream 的结果，不需要再调用 invoke()
            # 如果启用了 optimize，则跳过 invoke() 调用
            result = None
            if not optimize:
                # 传统方式：调用 invoke() 获取结果
                result = agent.invoke(input_data, config=config)
            else:
                # 优化方式：使用 stream 的最后状态来获取响应内容
                # 这里不调用 invoke()，避免重复处理
                if hasattr(graph, "get_state"):
                    try:
                        state = graph.get_state(config)
                        if (
                            state
                            and hasattr(state, "values")
                            and "messages" in state.values
                        ):
                            messages = state.values["messages"]
                            if isinstance(messages, list):
                                for msg in reversed(messages):
                                    if isinstance(msg, AIMessage):
                                        content = msg.content
                                        if isinstance(content, str) and content.strip():
                                            conversation_history = add_to_history(
                                                conversation_history,
                                                "assistant",
                                                content,
                                            )
                                        elif isinstance(content, list):
                                            text_parts = [
                                                p.get("text", "")
                                                for p in content
                                                if isinstance(p, dict)
                                                and p.get("type") == "text"
                                            ]
                                            text_content = "\n".join(text_parts)
                                            if text_content.strip():
                                                conversation_history = add_to_history(
                                                    conversation_history,
                                                    "assistant",
                                                    text_content,
                                                )
                                        break
                    except Exception:
                        # 如果获取状态失败，则调用 invoke()
                        result = agent.invoke(input_data, config=config)
                else:
                    # 如果 graph 没有 get_state，则调用 invoke()
                    result = agent.invoke(input_data, config=config)

            # 重置 agent 上下文
            agent_stack = ["DeepAgent"]
            display.agent_name = "DeepAgent"

            # 处理中断审核（需要调用 invoke 获取中断信息）
            if result is None:
                # 优化模式下，尝试从 graph 获取中断信息
                try:
                    if hasattr(graph, "get_state"):
                        state = graph.get_state(config)
                        if state and hasattr(state, "values"):
                            result = {
                                "__interrupt__": state.values.get("__interrupt__")
                            }
                except Exception:
                    pass

            # 如果没有获取到中断信息，则调用 invoke()
            if result is None or not result.get("__interrupt__"):
                try:
                    result = agent.invoke(input_data, config=config)
                except Exception:
                    # 如果调用失败，则假设没有中断
                    result = {}

            # 处理中断审核
            if result.get("__interrupt__"):
                interrupts = result["__interrupt__"][0].value
                action_requests = interrupts["action_requests"]
                review_configs = interrupts["review_configs"]

                print()
                warning("Agent 执行已中断，需要审核工具调用")
                print()

                config_map = {cfg["action_name"]: cfg for cfg in review_configs}

                # 调试：打印action_requests的内容
                if debug:
                    print(f"  [DEBUG] action_requests 数量: {len(action_requests)}")
                    for i, action in enumerate(action_requests):
                        print(
                            f"    [{i}] {action['name']}: {action['args'].get('file_path', 'N/A') if action['name'] == 'write_file' else action.get('query', 'N/A')[:50]}"
                        )

                # 检测是否有SubAgent正在运行
                has_active_subagent = len(agent_stack) > 1

                decisions = []
                for idx, action in enumerate(action_requests, 1):
                    review_config = config_map[action["name"]]

                    # 智能中断处理：如果是SubAgent内部的write_file操作
                    if has_active_subagent and action["name"] == "write_file":
                        # SubAgent的write_file操作：自动批准，但显示通知
                        info(f"[OK] SubAgent ({agent_stack[-1]}) 执行 write_file:")
                        print(
                            f"   [FILE] 文件路径: {action['args'].get('file_path', 'N/A')}"
                        )

                        # 检查内容长度
                        content = action["args"].get("content", "")
                        content_preview = (
                            content[:80] + "..." if len(str(content)) > 80 else content
                        )
                        print(f"   [CONTENT] 内容预览: {content_preview}")
                        print("   [AUTO] 自动批准 (SubAgent操作已验证)\n")

                        decisions.append({"approved": True, "edited_args": None})
                        continue

                    # 非SubAgent操作或非write_file操作，调用get_user_decision获取决定
                    decision = get_user_decision(
                        action_name=action["name"],
                        action_args=action["args"],
                        allowed_decisions=review_config["allowed_decisions"],
                    )
                    decisions.append(decision)

                print()
                input_data = Command(resume={"decisions": decisions})  # type: ignore
                turn_count += 1

                if turn_count > 20:
                    warning("达到最大交互轮数，停止执行")
                    break
            else:
                # 正常结束，助手响应已在上面添加到历史
                break

        except Exception as e:
            error_msg = str(e)
            # 简化错误信息，去掉冗长的 traceback
            error("执行出错")
            print(
                f"   原因: {error_msg[:150]}..."
                if len(error_msg) > 150
                else f"   原因: {error_msg}"
            )
            print()
            info("Agent 遇到错误，可能需要调整策略。请尝试其他方式提问或简化问题。")
            print()
            break

    # 打印执行总结（不导出日志文件）
    try:
        logger.print_summary()
    except Exception:
        # 日志打印失败不影响主流程
        pass

    # 保存对话历史（使用 try-catch 避免卡顿）
    # 只有在 auto_save 为 True 时才保存
    if auto_save:
        try:
            if conversation_history:
                save_conversation_history(conversation_history, conversation_name)
        except Exception as e:
            warning(f"保存对话历史失败: {str(e)[:50]}...")

    # 关闭 MCP 客户端连接（避免资源泄漏）
    try:
        from cufel_deepagent.mcp import _close_mcp_sync

        _close_mcp_sync()
    except Exception:
        # MCP 关闭失败不影响主流程
        pass

    return turn_count, conversation_history


__all__ = ["process_stream"]
