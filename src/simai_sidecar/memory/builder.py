"""Factory: map MemoryConfig → MemoryProvider."""
from __future__ import annotations

import logging
from pathlib import Path

from ..config import MemoryConfig
from .base import MemoryProvider
from .none import NoneMemoryProvider

log = logging.getLogger(__name__)


def build_memory_provider(cfg: MemoryConfig) -> MemoryProvider:
    if cfg.provider == "none":
        return NoneMemoryProvider()
    if cfg.provider == "simplemem":
        try:
            from .simplemem import SimpleMemProvider
            return SimpleMemProvider(
                storage_dir=Path(cfg.providers.simplemem.storage_dir).expanduser(),
                retention_days=cfg.providers.simplemem.retention_days,
            )
        except Exception as e:
            log.warning("simplemem unavailable (%s); falling back to NoneMemoryProvider", e)
            return NoneMemoryProvider()
    log.warning("memory provider '%s' not implemented in v1; falling back to none", cfg.provider)
    return NoneMemoryProvider()
