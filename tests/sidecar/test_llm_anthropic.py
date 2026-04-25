from unittest.mock import AsyncMock, MagicMock

import pytest

from simai_sidecar.errors import ProviderError
from simai_sidecar.llm.anthropic import AnthropicProvider
from simai_sidecar.llm.base import Message, TextReply


@pytest.mark.asyncio
async def test_anthropic_generate_returns_text(monkeypatch):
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
async def test_anthropic_propagates_provider_error(monkeypatch):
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
