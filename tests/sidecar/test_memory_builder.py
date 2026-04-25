from simai_sidecar.config import MemoryConfig, MemoryProvidersConfig, SimpleMemConfig
from simai_sidecar.memory.builder import build_memory_provider
from simai_sidecar.memory.none import NoneMemoryProvider


def test_build_none():
    cfg = MemoryConfig(provider="none")
    p = build_memory_provider(cfg)
    assert isinstance(p, NoneMemoryProvider)


def test_build_unknown_falls_back_to_none():
    # 'mem0' and 'supermemory' are accepted by the schema but not implemented in v1.
    cfg = MemoryConfig(provider="mem0")
    p = build_memory_provider(cfg)
    assert p.name == "none"   # graceful fallback w/ warning logged


def test_build_simplemem_returns_simplemem_or_falls_back(tmp_path):
    cfg = MemoryConfig(
        provider="simplemem",
        providers=MemoryProvidersConfig(simplemem=SimpleMemConfig(storage_dir=str(tmp_path))),
    )
    p = build_memory_provider(cfg)
    # Either the real adapter (if extras installed) or fallback to none.
    assert p.name in ("simplemem", "none")
