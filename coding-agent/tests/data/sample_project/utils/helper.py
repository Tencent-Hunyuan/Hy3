"""辅助函数集合。"""

import time


def now_iso() -> str:
    """返回当前时间的 ISO 字符串。"""
    return time.strftime("%Y-%m-%dT%H:%M:%S")
