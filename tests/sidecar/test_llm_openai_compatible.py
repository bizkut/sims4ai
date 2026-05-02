import json

import httpx
import pytest

from simai_sidecar.errors import ProviderError
from simai_sidecar.llm.base import (
    Message,
    StreamDelta,
    StreamEnd,
    StreamToolCalls,
    TextReply,
    ToolCallReply,
    ToolSchema,
)
from simai_sidecar.llm.openai_compatible import OpenAICompatibleProvider


@pytest.mark.asyncio
async def test_openai_compatible_generate_returns_text(monkeypatch):
    async def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.read().decode())
        assert payload["model"] == "gpt-test"
        assert request.headers["authorization"] == "Bearer sk-test"
        return httpx.Response(
            200,
            json={"choices": [{"message": {"role": "assistant", "content": "Sul sul!"}}]},
        )

    async_client = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: async_client(transport=httpx.MockTransport(handler), **kwargs),
    )
    p = OpenAICompatibleProvider(
        model="gpt-test",
        base_url="https://llm.example/v1",
        api_key="sk-test",
        timeout_s=20.0,
    )

    reply = await p.generate(system="be a sim", messages=[Message(role="user", content="hi")])

    assert isinstance(reply, TextReply)
    assert reply.text == "Sul sul!"
    assert reply.provider == "openai"


@pytest.mark.asyncio
async def test_openai_compatible_generate_returns_tool_call(monkeypatch):
    async def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.read().decode())
        assert "tools" in payload
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "tool_calls": [
                                {
                                    "id": "call_1",
                                    "type": "function",
                                    "function": {"name": "get_needs", "arguments": '{"sim_id":"1"}'},
                                }
                            ],
                        }
                    }
                ]
            },
        )

    async_client = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: async_client(transport=httpx.MockTransport(handler), **kwargs),
    )
    p = OpenAICompatibleProvider(
        model="gpt-test",
        base_url="https://llm.example/v1",
        api_key="sk-test",
        timeout_s=20.0,
    )

    reply = await p.generate(
        system="x",
        messages=[Message(role="user", content="check")],
        tools=[ToolSchema(name="get_needs", description="read needs", parameters={"type": "object"})],
    )

    assert isinstance(reply, ToolCallReply)
    assert reply.tool_calls == [{"id": "call_1", "name": "get_needs", "args": {"sim_id": "1"}}]


@pytest.mark.asyncio
async def test_openai_compatible_streams_text_and_tool_calls(monkeypatch):
    async def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            content=(
                b'data: {"choices":[{"delta":{"content":"Sul "}}]}\n\n'
                b'data: {"choices":[{"delta":{"content":"sul!"}}]}\n\n'
                b'data: {"choices":[{"delta":{"tool_calls":[{"index":0,"id":"call_1","function":{"name":"get_needs","arguments":"{\\"sim_id\\":"}}]}}]}\n\n'
                b'data: {"choices":[{"delta":{"tool_calls":[{"index":0,"function":{"arguments":"\\"1\\"}"}}]}}]}\n\n'
                b"data: [DONE]\n\n"
            ),
        )

    async_client = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: async_client(transport=httpx.MockTransport(handler), **kwargs),
    )
    p = OpenAICompatibleProvider(
        model="gpt-test",
        base_url="https://llm.example/v1",
        api_key="sk-test",
        timeout_s=20.0,
    )

    events = [
        ev
        async for ev in p.stream_generate(
            system="x",
            messages=[Message(role="user", content="hi")],
            tools=[ToolSchema(name="get_needs", description="read needs", parameters={"type": "object"})],
        )
    ]

    assert [ev.text for ev in events if isinstance(ev, StreamDelta)] == ["Sul ", "sul!"]
    tool_events = [ev for ev in events if isinstance(ev, StreamToolCalls)]
    assert tool_events[0].tool_calls == [{"id": "call_1", "name": "get_needs", "args": {"sim_id": "1"}}]
    assert isinstance(events[-1], StreamEnd)


def test_openai_compatible_missing_env_var_raises(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ProviderError):
        OpenAICompatibleProvider(
            model="gpt-test",
            base_url="https://llm.example/v1",
            api_key="${OPENAI_API_KEY}",
            timeout_s=20.0,
        )
