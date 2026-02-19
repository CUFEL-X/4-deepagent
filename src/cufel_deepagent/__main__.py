"""
命令行入口

提供 CLI 接口来运行 Deep Agent
"""

import argparse

from cufel_deepagent import run_interactive_mode, run_single_chat


def main():
    """主函数 - CLI 入口点"""
    parser = argparse.ArgumentParser(description="Deep Agent REPL 交互模式")
    parser.add_argument("-i", "--interactive", action="store_true", help="启动交互模式")
    parser.add_argument(
        "--debug", action="store_true", help="开启调试模式 (显示节点执行情况)"
    )
    parser.add_argument(
        "-r", "--run", type=str, metavar="PROMPT", help="运行单次对话，直接传入提示词"
    )

    args = parser.parse_args()

    if args.run:
        run_single_chat(args.run, debug=args.debug)
    elif args.interactive:
        print("Starting interactive mode...\n")
        run_interactive_mode(debug=args.debug)
    else:
        # 默认单次交互
        print("运行默认单次交互...\n")
        run_single_chat("你好，今天天气如何", debug=args.debug)


if __name__ == "__main__":
    main()
