"""
一键运行全部 Hy3 示例并收集输出。

用法：
    export HY3_BASE_URL="https://tokenhub.tencentmaas.com/v1"
    export HY3_API_KEY="<你的密钥>"
    export HY3_MODEL="hy3"
    python run_all.py

结果会打印到终端，并写入 ./_outputs/<name>.txt 供核对。
"""
import os
import subprocess
import sys
from pathlib import Path

EXAMPLES = [
    "basic_chat",
    "streaming",
    "latency_compare",
    "tool_calling",
    "reasoning_mode",
    "error_handling",
]

HERE = Path(__file__).resolve().parent
OUT = HERE / "_outputs"


def main() -> int:
    for var in ("HY3_BASE_URL", "HY3_API_KEY", "HY3_MODEL"):
        if not os.getenv(var):
            print(f"[!] 缺少环境变量 {var}，请先 export 后再运行。")
            return 1

    OUT.mkdir(exist_ok=True)
    failures = []
    for name in EXAMPLES:
        script = HERE / f"{name}.py"
        print(f"\n===== {name} =====")
        proc = subprocess.run(
            [sys.executable, str(script)],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        output = (proc.stdout or "") + (proc.stderr or "")
        print(output.rstrip())
        (OUT / f"{name}.txt").write_text(output, encoding="utf-8")
        if proc.returncode != 0:
            failures.append(name)
            print(f"[x] {name} 退出码 {proc.returncode}")
        else:
            print(f"[ok] {name}")

    print("\n================ 汇总 ================")
    print(f"成功 {len(EXAMPLES) - len(failures)}/{len(EXAMPLES)}，输出已保存到 {OUT}")
    if failures:
        print("失败：" + ", ".join(failures))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
