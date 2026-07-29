"""
Hy3 API 客户端封装
通过 OpenAI 兼容接口调用 Hy3 模型
"""

import os
from typing import Optional
from openai import OpenAI
from dotenv import load_dotenv

# 加载 .env 文件中的环境变量
load_dotenv()


class Hy3Client:
    """Hy3 API 客户端"""

    def __init__(self, timeout: int = 360):
        self.base_url = os.environ.get(
            "HY3_BASE_URL", "https://tokenhub.tencentmaas.com/v1"
        )
        self.api_key = os.environ.get("HY3_API_KEY", "")
        self.model_name = os.environ.get("HY3_MODEL_NAME", "hy3")
        self.client = OpenAI(
            base_url=self.base_url,
            api_key=self.api_key,
            timeout=timeout,
        )

    def chat(
        self,
        messages: list[dict],
        reasoning_effort: Optional[str] = "medium",
        temperature: float = 0.7,
        max_tokens: int = 8192,
    ) -> str:
        """调用 Hy3 进行对话

        Args:
            messages: 对话消息列表
            reasoning_effort: 推理强度, "high" / "medium" / "no_think"
            temperature: 温度参数
            max_tokens: 最大生成 token 数

        Returns:
            模型回复文本
        """
        kwargs = {
            "model": self.model_name,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        # Hy3 支持 reasoning_effort 参数控制推理深度
        if reasoning_effort:
            kwargs["extra_body"] = {"reasoning_effort": reasoning_effort}

        response = self.client.chat.completions.create(**kwargs)
        return response.choices[0].message.content
