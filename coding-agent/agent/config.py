"""配置加载：环境变量 / .env 优先，CLI 覆盖。"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# 从包所在目录定位 .env（项目根），避免依赖当前工作目录。
# override=True：项目 .env 优先于已存在的 shell 环境变量（防止残留 env 覆盖配置）；
# CLI 参数仍最高优先（见 Config.load 的 overrides 判断），不受影响。
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_PROJECT_ROOT / ".env", override=True)
load_dotenv(override=True)  # 允许 CWD 的 .env 进一步覆盖（仍不覆盖 CLI 参数）

DEFAULT_BASE_URL = "https://tokenhub.tencentmaas.com/v1"


@dataclass
class Config:
    api_key: str
    base_url: str = DEFAULT_BASE_URL
    model: str = "hy3"
    display_model: str = "hy3"  # 仅在 UI 横幅展示用，不影响真实请求
    workspace: Path = Path(".")
    max_iter: int = 25
    auto_approve: bool = False
    reasoning_effort: str | None = None
    provider: str = "openai"
    skills_dir: str = "skills"

    @classmethod
    def load(cls, **overrides) -> "Config":
        api_key = (
            overrides.get("api_key")
            or os.getenv("API_KEY")
            or os.getenv("HY3_API_KEY")
            or os.getenv("OPENAI_API_KEY")
        )
        if not api_key:
            raise ValueError(
                "缺少 API Key：请设置环境变量 API_KEY / HY3_API_KEY，或在 .env 中配置"
            )

        base_url = (
            overrides.get("base_url")
            or os.getenv("API_BASE_URL")
            or os.getenv("HY3_BASE_URL")
            or DEFAULT_BASE_URL
        )
        model = overrides.get("model") or os.getenv("MODEL") or os.getenv("HY3_MODEL") or "hy3"
        # 展示用模型名：固定为 hy3（可用 DISPLAY_MODEL 环境变量覆盖），不参与真实 API 调用
        display_model = os.getenv("DISPLAY_MODEL") or "hy3"
        ws = overrides.get("workspace") or os.getenv("WORKSPACE") or "."
        max_iter = int(overrides.get("max_iter") or os.getenv("MAX_ITER") or 25)
        auto = bool(overrides.get("auto_approve", False)) or os.getenv(
            "AUTO_APPROVE", "false"
        ).lower() in ("1", "true", "yes")
        re = overrides.get("reasoning_effort") or os.getenv("REASONING_EFFORT") or None
        provider = overrides.get("provider") or os.getenv("PROVIDER") or "openai"
        skills_dir = overrides.get("skills_dir") or os.getenv("SKILLS_DIR") or "skills"

        return cls(
            api_key=api_key,
            base_url=base_url,
            model=model,
            display_model=display_model,
            workspace=Path(ws).resolve(),
            max_iter=max_iter,
            auto_approve=auto,
            reasoning_effort=re,
            provider=provider,
            skills_dir=skills_dir,
        )
