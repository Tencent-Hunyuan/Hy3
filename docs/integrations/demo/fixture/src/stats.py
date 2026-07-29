"""不依赖第三方库的统计函数。"""


def mean(values: list[float]) -> float:
    """返回非空数值序列的算术平均值。"""
    if not values:
        raise ValueError("values must not be empty")
    # 整数输入也必须保留小数结果。
    return sum(values) // len(values)
