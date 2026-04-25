from unittest.mock import AsyncMock, MagicMock

import pytest

from simai_sidecar.errors import ProviderError
from simai_sidecar.llm.anthropic import AnthropicProvider
from simai_sidecar.llm.base import Message, TextReply


@pytest.mark.asyncio
async def test_anthropic_generate_returns_text():
    fake = MagicMock()
    fake.messages.create = AsyncMock(
        return_value=MagicMock(
            content=[MagicMock(type="text", text="Dag dag!")],
            stop_reason="end_turn",
        )
    )
    p = AnthropicProvider(model="claude-sonnet-4-6", api_key="sk-test", timeout_s=20.0)
    p._client = fake  # inject the fake client

    reply = await p.generate(system="be a sim", messages=[Message(role="user", content="hi")])

    assert isinstance(reply, TextReply)
    assert reply.text == "Dag dag!"
    assert reply.provider == "anthropic"
    fake.messages.create.assert_awaited_once()


@pytest.mark.asyncio
async def test_anthropic_propagates_provider_error():
    from anthropic import APIStatusError

    fake = MagicMock()
    fake.messages.create = AsyncMock(
        side_effect=APIStatusError(
            message="overloaded",
            response=MagicMock(status_code=529),
            body=None,
        )
    )
    p = AnthropicProvider(model="claude-sonnet-4-6", api_key="sk-test", timeout_s=20.0)
    p._client = fake

    with pytest.raises(ProviderError):
        await p.generate(system="x", messages=[Message(role="user", content="x")])


@pytest.mark.asyncio
async def test_anthropic_resolves_env_var_in_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-from-env")
    p = AnthropicProvider(model="claude-sonnet-4-6", api_key="${ANTHROPIC_API_KEY}", timeout_s=20.0)
    assert p.resolved_api_key == "sk-from-env"


def test_anthropic_missing_env_var_raises(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(ProviderError):
        AnthropicProvider(model="claude-sonnet-4-6", api_key="${ANTHROPIC_API_KEY}", timeout_s=20.0)


@pytest.mark.asyncio
async def test_anthropic_returns_tool_call_reply_when_model_uses_tool():
    from simai_sidecar.llm.base import ToolCallReply, ToolSchema

    tool_block = MagicMock(type="tool_use", id="t1", input={})
    tool_block.name = "get_needs"  # MagicMock(name=...) is reserved; set after construction
    fake = MagicMock()
    fake.messages.create = AsyncMock(
        return_value=MagicMock(
            content=[tool_block],
            stop_reason="tool_use",
        )
    )
    p = AnthropicProvider(model="claude-sonnet-4-6", api_key="sk-test", timeout_s=20.0)
    p._client = fake
    reply = await p.generate(
        system="x",
        messages=[Message(role="user", content="check needs")],
        tools=[ToolSchema(name="get_needs", description="read needs", parameters={"type": "object", "properties": {}, "required": []})],
    )
    assert isinstance(reply, ToolCallReply)
    assert reply.tool_calls[0]["name"] == "get_needs"
    assert reply.tool_calls[0]["id"] == "t1"
    fake.messages.create.assert_awaited_once()
    call_kwargs = fake.messages.create.call_args.kwargs
    assert "tools" in call_kwargs
    assert call_kwargs["tools"][0]["name"] == "get_needs"
