"""从任意目录启动 Hy3 Coding Agent。

用法（任意目录均可）：
    python D:/test/hunyuan/coding-agent/run.py [--auto] [--workspace ...] ...

原理：脚本所在目录即项目根，加入 sys.path 后即可 `import agent`；
配置 .env 由 agent.config 从包所在目录定位，也无需站在项目根。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent.cli import main

if __name__ == "__main__":
    main()
