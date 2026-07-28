"""应用入口。

真实数据测试会验证 glob('**/*.py') 能命中本文件。
"""


def main() -> None:
    from main import fib, factorial

    print("fib(10) =", fib(10))
    print("factorial(5) =", factorial(5))


if __name__ == "__main__":
    main()
