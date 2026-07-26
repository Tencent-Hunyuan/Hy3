import os

from dotenv import load_dotenv
from openai import AsyncOpenAI

load_dotenv()


class Hy3Client:
    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
    ) -> None:
        resolved_api_key = api_key or os.getenv("HY3_API_KEY")
        if not resolved_api_key:
            raise RuntimeError("HY3_API_KEY is not set")

        resolved_base_url = (
            base_url
            or os.getenv("HY3_BASE_URL")
            or "https://tokenhub.tencentmaas.com/v1"
        )
        resolved_model = model or os.getenv("HY3_MODEL") or "hy3"

        self._model = resolved_model
        self._client = AsyncOpenAI(
            api_key=resolved_api_key,
            base_url=resolved_base_url,
        )

    async def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        reasoning_effort: str = "high",
    ) -> str:
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.9,
            top_p=1.0,
            extra_body={
                "reasoning_effort": reasoning_effort,
            },
        )
        content = response.choices[0].message.content
        if not content:
            raise RuntimeError("No content returned from Hy3")
        return content
