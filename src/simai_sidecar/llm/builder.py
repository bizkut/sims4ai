"""Factory: map LLMConfig → ProviderChain."""
from __future__ import annotations

import logging

from ..config import LLMConfig
from .anthropic import AnthropicProvider
from .base import LLMProvider
from .chain import ProviderChain
from .ollama import OllamaProvider

log = logging.getLogger(__name__)


def build_chain(cfg: LLMConfig) -> ProviderChain:
    providers: list[LLMProvider] = []
    for name in cfg.chain:
        if name == "ollama":
            o = cfg.providers.ollama
            providers.append(OllamaProvider(model=o.model, base_url=o.base_url, timeout_s=o.timeout_s))
        elif name == "anthropic":
            a = cfg.providers.anthropic
            providers.append(AnthropicProvider(model=a.model, api_key=a.api_key, timeout_s=a.timeout_s))
        else:
            log.warning("ignoring unknown provider in chain: %s", name)
    return ProviderChain(providers, confirm_paid_fallback=cfg.confirm_paid_fallback)
