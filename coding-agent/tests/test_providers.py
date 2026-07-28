from agent.llm_client import ChatResult, LLMClient
from providers import create_provider
from providers.anthropic_provider import AnthropicProvider
from providers.openai_provider import OpenAIProvider


def test_create_provider_default_openai():
    p = create_provider("openai", base_url="x", api_key="y", model="m")
    assert isinstance(p, OpenAIProvider)


def test_create_provider_anthropic():
    p = create_provider("anthropic", api_key="k", model="claude-x")
    assert isinstance(p, AnthropicProvider)


def test_llmclient_delegates():
    client = LLMClient(base_url="x", api_key="y", model="m")

    class FakeProvider:
        def chat(self, messages, tools=None):
            return ChatResult(content="delegated", tool_calls=[])

        def chat_stream(self, messages, tools=None):
            yield {"type": "done", "result": ChatResult(content="streamed", tool_calls=[])}

    client.provider = FakeProvider()
    assert client.chat([{"role": "user", "content": "hi"}]).content == "delegated"
    evs = list(client.chat_stream([{"role": "user", "content": "hi"}]))
    assert evs[0]["result"].content == "streamed"
