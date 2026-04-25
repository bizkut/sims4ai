import pytest
from pytest_httpx import HTTPXMock

from simai_sidecar.errors import ProviderError
from simai_sidecar.llm.base import Message, TextReply
from simai_sidecar.llm.ollama import OllamaProvider


@pytest.mark.asyncio
async def test_ollama_generate_returns_text(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url="http://localhost:11434/api/chat",
        json={"message": {"role": "assistant", "content": "Sul sul!"}, "done": True},
    )
    p = OllamaProvider(model="llama3.1:8b", base_url="http://localhost:11434", timeout_s=8.0)
    reply = await p.generate(system="be a sim", messages=[Message(role="user", content="hi")])
    assert isinstance(reply, TextReply)
    assert reply.text == "Sul sul!"
    assert reply.provider == "ollama"


@pytest.mark.asyncio
async def test_ollama_5xx_raises_provider_error(httpx_mock: HTTPXMock):
    httpx_mock.add_response(url="http://localhost:11434/api/chat", status_code=503)
    p = OllamaProvider(model="llama3.1:8b", base_url="http://localhost:11434", timeout_s=8.0)
    with pytest.raises(ProviderError):
        await p.generate(system="x", messages=[Message(role="user", content="x")])


@pytest.mark.asyncio
async def test_ollama_health_ok(httpx_mock: HTTPXMock):
    httpx_mock.add_response(url="http://localhost:11434/api/tags", json={"models": [{"name": "llama3.1:8b"}]})
    p = OllamaProvider(model="llama3.1:8b", base_url="http://localhost:11434", timeout_s=8.0)
    h = await p.health()
    assert h.healthy is True
    assert h.name == "ollama"


@pytest.mark.asyncio
async def test_ollama_health_failing(httpx_mock: HTTPXMock):
    httpx_mock.add_exception(Exception("connection refused"))
    p = OllamaProvider(model="llama3.1:8b", base_url="http://localhost:11434", timeout_s=1.0)
    h = await p.health()
    assert h.healthy is False
    assert h.last_error is not None
