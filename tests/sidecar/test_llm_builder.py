import pytest

from simai_sidecar.config import LLMConfig
from simai_sidecar.llm.anthropic import AnthropicProvider
from simai_sidecar.llm.builder import build_chain
from simai_sidecar.llm.ollama import OllamaProvider
from simai_sidecar.llm.openai_compatible import OpenAICompatibleProvider


def test_build_chain_in_order(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    cfg = LLMConfig(chain=["ollama", "anthropic"])
    chain = build_chain(cfg)
    assert [p.name for p in chain._providers] == ["ollama", "anthropic"]
    assert isinstance(chain._providers[0], OllamaProvider)
    assert isinstance(chain._providers[1], AnthropicProvider)


def test_build_chain_skips_unknown_provider_names():
    cfg = LLMConfig(chain=["ollama", "noplenty"])
    chain = build_chain(cfg)
    assert [p.name for p in chain._providers] == ["ollama"]


def test_build_chain_supports_openai_compatible(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    cfg = LLMConfig(chain=["openai"])
    chain = build_chain(cfg)
    assert [p.name for p in chain._providers] == ["openai"]
    assert isinstance(chain._providers[0], OpenAICompatibleProvider)


def test_build_chain_empty_after_filter_raises():
    cfg = LLMConfig(chain=["unknown1", "unknown2"])
    with pytest.raises(ValueError):
        build_chain(cfg)
