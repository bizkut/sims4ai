from simai_sidecar.llm.base import (
    AssistantMessage,
    Message,
    ProviderHealth,
    TextReply,
    ToolCallReply,
)


def test_text_reply_carries_text_and_provider():
    reply = TextReply(text="hi", provider="ollama")
    assert reply.text == "hi"
    assert reply.provider == "ollama"
    # Discriminator field
    assert reply.kind == "text"


def test_tool_call_reply_carries_tool_calls():
    reply = ToolCallReply(
        tool_calls=[{"name": "get_needs", "args": {}}],
        provider="anthropic",
    )
    assert reply.kind == "tool_calls"
    assert reply.tool_calls[0]["name"] == "get_needs"


def test_assistant_message_is_discriminated_union():
    # Both shapes must be assignable to AssistantMessage
    a: AssistantMessage = TextReply(text="x", provider="p")
    b: AssistantMessage = ToolCallReply(tool_calls=[], provider="p")
    assert a.kind == "text"
    assert b.kind == "tool_calls"


def test_message_round_trip():
    m = Message(role="user", content="hello")
    assert m.role == "user"
    assert m.content == "hello"


def test_provider_health_fields():
    h = ProviderHealth(name="ollama", healthy=True, last_error=None, latency_ms=42.0)
    assert h.healthy is True
    assert h.latency_ms == 42.0
