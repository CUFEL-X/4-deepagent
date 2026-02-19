"""
主程序入口

使用新的 cufel_deepagent 包来运行 Deep Agent
支持以下运行方式：
  1. uv run  main.py                     - 默认单轮交互 (你好)
  2. uv run  main.py --interactive       - 交互模式
  3. uv run  main.py --run "你的问题"     - 单轮交互 (自定义)
  4. uv run  main.py -c 对话名称          - 交互模式 (指定对话名称)
  5. uv run  main.py --run "问题" -c 名称 - 单轮对话 (指定对话名称)
"""

import argparse
from cufel_deepagent import run_interactive_mode, run_single_chat


def main() -> None:
    """主函数 - 支持多种运行模式"""
    parser = argparse.ArgumentParser(description="Deep Agent - 支持交互模式和单轮对话")
    parser.add_argument(
        "-i", "--interactive", action="store_true", help="启动交互模式 (多轮对话)"
    )
    parser.add_argument(
        "-r", "--run", type=str, metavar="PROMPT", help="运行单轮对话，传入提示词"
    )
    parser.add_argument(
        "-c",
        "--conversation",
        type=str,
        metavar="NAME",
        help="指定对话名称，用于隔离不同对话的历史",
    )
    parser.add_argument(
        "--debug", action="store_true", help="开启调试模式 (显示节点执行情况)"
    )

    args: argparse.Namespace = parser.parse_args()

    # 获取对话名称
    conversation_name: str | None = args.conversation

    if args.run:
        # 自定义单轮对话
        run_single_chat(args.run, debug=args.debug, conversation_name=conversation_name)
    elif args.interactive:
        # 交互模式
        run_interactive_mode(debug=args.debug, conversation_name=conversation_name)
    else:
        # 默认单轮对话 (不传参数时的默认行为)
        print("=" * 60)
        print("运行默认单轮交互示例 (你好)")
        if conversation_name:
            print(f"对话名称: {conversation_name}")
        print("=" * 60)
        run_single_chat("你好", debug=args.debug, conversation_name=conversation_name)


if __name__ == "__main__":
    main()
