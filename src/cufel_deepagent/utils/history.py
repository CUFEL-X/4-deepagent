"""
对话历史管理

提供对话历史的加载、保存、更新功能
"""

import os
import json
from datetime import datetime

from cufel_deepagent.config import Config


def has_conversation_history(conversation_name: str | None = None) -> bool:
    """检查是否存在对话历史文件

    Args:
        conversation_name: 对话名称，None 则检查默认对话历史

    Returns:
        如果存在对话历史文件返回 True，否则返回 False
    """
    history_file = Config.get_conversation_history_file(conversation_name)
    return os.path.exists(history_file)


def load_conversation_history(
    conversation_name: str | None = None,
) -> list[dict[str, any]]:
    """加载历史对话记录

    Args:
        conversation_name: 对话名称，None 则使用默认名称

    Returns:
        历史对话记录列表
    """
    history_file = Config.get_conversation_history_file(conversation_name)

    if os.path.exists(history_file):
        try:
            with open(history_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[WARN] 加载对话历史失败: {e}")
            return []
    return []


def save_conversation_history(
    new_history: list[dict[str, any]], conversation_name: str | None = None
) -> None:
    """保存对话历史记录（只保存新增的内容）

    Args:
        new_history: 要保存的新历史记录
        conversation_name: 对话名称，None 则使用默认名称
    """
    try:
        history_file = Config.get_conversation_history_file(conversation_name)

        # 先加载已有历史
        existing_history = load_conversation_history(conversation_name)

        # 找出新增的记录（根据内容判断，避免重复）
        saved_contents = {(h.get("role"), h.get("content")) for h in existing_history}

        # 合并历史，保留已有记录 + 新记录
        merged_history = existing_history.copy()
        for item in new_history:
            key = (item.get("role"), item.get("content"))
            if key not in saved_contents:
                merged_history.append(item)

        # 只保留最近100条
        if len(merged_history) > 100:
            merged_history = merged_history[-100:]

        # 确保目录存在
        os.makedirs(os.path.dirname(history_file), exist_ok=True)
        with open(history_file, "w", encoding="utf-8") as f:
            json.dump(merged_history, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[WARN] 保存对话历史失败: {e}")


def add_to_history(
    history: list[dict[str, any]], role: str, content: any
) -> list[dict[str, any]]:
    """添加对话到历史记录"""
    history.append(
        {
            "role": role,
            "content": content if isinstance(content, str) else str(content),
            "timestamp": datetime.now().isoformat(),
        }
    )
    # 只保留最近100条记录
    if len(history) > 100:
        history = history[-100:]
    return history


__all__ = [
    "has_conversation_history",
    "load_conversation_history",
    "save_conversation_history",
    "add_to_history",
]
