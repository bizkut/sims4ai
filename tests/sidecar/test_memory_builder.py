import pytest

from simai_sidecar.config import LLMConfig, MemoryConfig, MemoryProvidersConfig, SimpleMemConfig
from simai_sidecar.memory.builder import build_memory_provider
from simai_sidecar.memory.none import NoneMemoryProvider


def test_build_none():
    cfg = MemoryConfig(provider="none")
    p = build_memory_provider(cfg)
    assert isinstance(p, NoneMemoryProvider)


def test_unknown_memory_provider_is_rejected():
    with pytest.raises(ValueError) as exc_info:
        MemoryConfig(provider="mem0")
    assert "simplemem" in str(exc_info.value)
    assert "none" in str(exc_info.value)


def test_build_simplemem_returns_simplemem_or_falls_back(tmp_path):
    cfg = MemoryConfig(
        provider="simplemem",
        providers=MemoryProvidersConfig(simplemem=SimpleMemConfig(storage_dir=str(tmp_path))),
    )
    p = build_memory_provider(cfg)
    # Either the real adapter (if extras installed) or fallback to none.
    assert p.name in ("simplemem", "none")


def test_build_simplemem_passes_openai_config(tmp_path, monkeypatch):
    import simai_sidecar.memory.simplemem as simplemem_mod

    captured = {}

    class FakeSimpleMemProvider:
        name = "simplemem"

        def __init__(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setattr(simplemem_mod, "SimpleMemProvider", FakeSimpleMemProvider)
    cfg = MemoryConfig(
        provider="simplemem",
        providers=MemoryProvidersConfig(
            simplemem=SimpleMemConfig(
                storage_dir=str(tmp_path),
                llm_provider="openai",
                embedding_model="Qwen/Qwen3-Embedding-0.6B",
            )
        ),
    )
    llm_cfg = LLMConfig()
    llm_cfg.providers.openai.api_key = "sk-test"
    llm_cfg.providers.openai.model = "gpt-4o"
    llm_cfg.providers.openai.base_url = "https://api.openai.com/v1"

    p = build_memory_provider(cfg, llm_cfg)

    assert p.name == "simplemem"
    assert captured["api_key"] == "sk-test"
    assert captured["model"] == "gpt-4o"
    assert captured["base_url"] == "https://api.openai.com/v1"
    assert captured["embedding_model"] == "Qwen/Qwen3-Embedding-0.6B"
