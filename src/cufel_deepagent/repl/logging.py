"""
REPL 日志和输出工具

提供统一的日志打印和格式化输出功能
"""

from enum import Enum


class LogLevel(Enum):
    """日志级别"""

    INFO = "INFO"
    WARN = "WARN"
    ERROR = "ERROR"


def log(level: LogLevel, text: str) -> None:
    """统一的日志打印

    Args:
        level: 日志级别
        text: 日志文本
    """
    from cufel_deepagent.repl.colors import Colors

    if level == LogLevel.INFO:
        prefix = Colors.color(Colors.BRIGHT_CYAN, "[INFO]")
    elif level == LogLevel.WARN:
        prefix = Colors.color(Colors.BRIGHT_YELLOW, "[WARN]")
    else:
        prefix = Colors.color(Colors.BRIGHT_RED, "[ERROR]")

    print(f"{prefix} {text}")


def separator(length: int = 80) -> None:
    """打印分隔线

    Args:
        length: 分隔线长度
    """
    from cufel_deepagent.repl.colors import Colors

    print(Colors.color(Colors.BRIGHT_BLACK, "─" * length))


def header(text: str, length: int = 80) -> None:
    """打印标题（带分隔线）

    Args:
        text: 标题文本
        length: 分隔线长度
    """
    from cufel_deepagent.repl.colors import Colors

    print()
    separator(length)
    print(Colors.color(Colors.BRIGHT_CYAN, Colors.bold(text)))
    separator(length)


# 便捷函数
def info(text: str) -> None:
    """打印信息"""
    log(LogLevel.INFO, text)


def warning(text: str) -> None:
    """打印警告"""
    log(LogLevel.WARN, text)


def error(text: str) -> None:
    """打印错误"""
    log(LogLevel.ERROR, text)
