"""
REPL 颜色管理模块

提供统一的 ANSI 颜色支持，用于美化 CLI 输出界面
"""


class Colors:
    """ANSI 颜色码管理类"""

    # 重置样式
    RESET = "\033[0m"
    BOLD = "\033[1m"

    # 基础色 (30-37)
    BLACK = 30
    RED = 31
    GREEN = 32
    YELLOW = 33
    BLUE = 34
    PURPLE = 35
    CYAN = 36
    WHITE = 37

    # 亮色 (90-97)
    BRIGHT_BLACK = 90
    BRIGHT_RED = 91
    BRIGHT_GREEN = 92
    BRIGHT_YELLOW = 93
    BRIGHT_BLUE = 94
    BRIGHT_PURPLE = 95
    BRIGHT_CYAN = 96
    BRIGHT_WHITE = 97

    @classmethod
    def color(cls, color_code: int, text: str) -> str:
        """应用颜色到文本

        Args:
            color_code: 颜色码 (如 Colors.GREEN)
            text: 要着色的文本

        Returns:
            带颜色格式的文本
        """
        return f"\033[{color_code}m{text}\033[0m"

    @classmethod
    def bold(cls, text: str) -> str:
        """加粗文本"""
        return f"{cls.BOLD}{text}{cls.RESET}"

    @classmethod
    def green(cls, text: str) -> str:
        """绿色文本"""
        return cls.color(cls.GREEN, text)

    @classmethod
    def red(cls, text: str) -> str:
        """红色文本"""
        return cls.color(cls.RED, text)

    @classmethod
    def yellow(cls, text: str) -> str:
        """黄色文本"""
        return cls.color(cls.YELLOW, text)

    @classmethod
    def cyan(cls, text: str) -> str:
        """青色文本"""
        return cls.color(cls.CYAN, text)

    @classmethod
    def blue(cls, text: str) -> str:
        """蓝色文本"""
        return cls.color(cls.BLUE, text)

    @classmethod
    def bright_green(cls, text: str) -> str:
        """亮绿色文本"""
        return cls.color(cls.BRIGHT_GREEN, text)

    @classmethod
    def bright_red(cls, text: str) -> str:
        """亮红色文本"""
        return cls.color(cls.BRIGHT_RED, text)

    @classmethod
    def bright_yellow(cls, text: str) -> str:
        """亮黄色文本"""
        return cls.color(cls.BRIGHT_YELLOW, text)

    @classmethod
    def bright_cyan(cls, text: str) -> str:
        """亮青色文本"""
        return cls.color(cls.BRIGHT_CYAN, text)

    @classmethod
    def bright_white(cls, text: str) -> str:
        """亮白色文本"""
        return cls.color(cls.BRIGHT_WHITE, text)


class Icons:
    """常用图标"""

    SUCCESS = "✓"
    ERROR = "✗"
    WARNING = "⚠"
    INFO = "ℹ"
    USER = "👤"
    AGENT = "🤖"
    TOOL = "🔧"
    LOADING = "◐"


class Formatters:
    """常用格式"""

    SEPARATOR = "─" * 80
    DOUBLE_SEPARATOR = "═" * 80

    @classmethod
    def header(cls, text: str) -> str:
        """带分隔线的标题"""
        return (
            f"\n{Colors.color(Colors.BRIGHT_BLACK, cls.SEPARATOR)}\n"
            f"{Colors.color(Colors.BRIGHT_CYAN, Colors.BOLD, text)}\n"
            f"{Colors.color(Colors.BRIGHT_BLACK, cls.SEPARATOR)}"
        )

    @classmethod
    def section(cls, text: str) -> str:
        """小节标题"""
        return f"\n{Colors.color(Colors.BRIGHT_YELLOW, Colors.BOLD, text)}"

    @classmethod
    def success(cls, text: str) -> str:
        """成功消息"""
        return Colors.bright_green(f"{Icons.SUCCESS} {text}")

    @classmethod
    def error(cls, text: str) -> str:
        """错误消息"""
        return Colors.bright_red(f"{Icons.ERROR} {text}")

    @classmethod
    def warning(cls, text: str) -> str:
        """警告消息"""
        return Colors.bright_yellow(f"{Icons.WARNING} {text}")

    @classmethod
    def info(cls, text: str) -> str:
        """信息消息"""
        return Colors.bright_cyan(f"{Icons.INFO} {text}")


__all__ = ["Colors", "Icons", "Formatters"]
