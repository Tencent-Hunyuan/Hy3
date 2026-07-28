"""示例模块：计算斐波那契数列与阶乘。

用于真实数据驱动测试：让 read_file / list_files / glob 工具在真实文件上执行。
"""


def fib(n: int) -> int:
    """返回第 n 个斐波那契数（n 从 0 开始）。"""
    if n < 0:
        raise ValueError("n 必须为非负整数")
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def factorial(n: int) -> int:
    """返回 n 的阶乘。"""
    if n < 0:
        raise ValueError("n 必须为非负整数")
    result = 1
    for i in range(2, n + 1):
        result *= i
    return result


__all__ = ["fib", "factorial"]
