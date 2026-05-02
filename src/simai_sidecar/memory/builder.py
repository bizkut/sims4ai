"""Factory: map MemoryConfig → MemoryProvider."""
from __future__ import annotations

import logging
from pathlib import Path

from ..config import LLMConfig, MemoryConfig
from ..llm.openai_compatible import _resolve_env_var
from .base import MemoryProvider
from .none import NoneMemoryProvider

log = logging.getLogger(__name__)


def _simplemem_llm_kwargs(memory_cfg: MemoryConfig, llm_cfg: LLMConfig | None) -> dict[str, str]:
    if llm_cfg is None:
        return {}
    provider_name = memory_cfg.providers.simplemem.llm_provider
    if provider_name != "openai":
        log.warning(
            "simplemem llm_provider=%r is not directly configurable; using simplemem defaults",
            provider_name,
        )
        return {}
    openai = llm_cfg.providers.openai
    return {
        "api_key": _resolve_env_var(openai.api_key),
        "model": openai.model,
        "base_url": openai.base_url,
    }


def build_memory_provider(cfg: MemoryConfig, llm_cfg: LLMConfig | None = None) -> MemoryProvider:
    if cfg.provider == "none":
        return NoneMemoryProvider()
    if cfg.provider == "simplemem":
        try:
            from .simplemem import SimpleMemProvider
            llm_kwargs = _simplemem_llm_kwargs(cfg, llm_cfg)
            return SimpleMemProvider(
                storage_dir=Path(cfg.providers.simplemem.storage_dir).expanduser(),
                retention_days=cfg.providers.simplemem.retention_days,
                api_key=llm_kwargs.get("api_key"),
                model=llm_kwargs.get("model"),
                base_url=llm_kwargs.get("base_url"),
                embedding_model=cfg.providers.simplemem.embedding_model,
            )
        except Exception as e:
            log.warning("simplemem unavailable (%s); falling back to NoneMemoryProvider", e)
            return NoneMemoryProvider()
    log.warning("memory provider '%s' not implemented in v1; falling back to none", cfg.provider)
    return NoneMemoryProvider()
