"""SimpleMem adapter — wraps simplemem_router with a per-scope client.

Designed so the simplemem PyPI package is a soft dep; when missing, construction
raises ConfigError unless a client_factory is injected (used by tests).
"""
from __future__ import annotations

import asyncio
import importlib
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from ..errors import ConfigError
from .base import MemKey, Memory, ResetScope, Turn


def _default_client_factory(storage_dir: Path) -> Callable[[MemKey], Any]:
    try:
        simplemem = importlib.import_module("simplemem_router")
    except ImportError as e:
        raise ConfigError(
            "the 'simplemem' extra is not installed",
            hint="`pip install 'simai-sidecar[simplemem]'`, or set memory.provider = 'none'",
        ) from e

    storage_dir.mkdir(parents=True, exist_ok=True)

    def _factory(scope: MemKey) -> Any:
        scope_dir = storage_dir / "_".join(scope)
        scope_dir.mkdir(parents=True, exist_ok=True)
        return simplemem.create(storage_dir=str(scope_dir))

    return _factory


class SimpleMemProvider:
    name = "simplemem"

    def __init__(
        self,
        storage_dir: Path | str | None = None,
        client_factory: Callable[[MemKey], Any] | None = None,
    ) -> None:
        if client_factory is None:
            if storage_dir is None:
                raise ConfigError("SimpleMemProvider requires storage_dir or client_factory")
            self._factory = _default_client_factory(Path(storage_dir).expanduser())
        else:
            self._factory = client_factory
        self._clients: dict[MemKey, Any] = {}

    def _get(self, scope: MemKey) -> Any:
        if scope not in self._clients:
            self._clients[scope] = self._factory(scope)
        return self._clients[scope]

    async def add(self, key: MemKey, turns: list[Turn], metadata: dict[str, Any] | None = None) -> None:
        _ = metadata
        client = self._get(key)
        ts = int(time.time())
        # Run the (possibly blocking) library calls off the event loop.
        def _do() -> None:
            for t in turns:
                client.add_dialogue(t.role, t.content, ts)
            if hasattr(client, "finalize"):
                client.finalize()
        await asyncio.to_thread(_do)

    async def search(self, key: MemKey, query: str, k: int = 5) -> list[Memory]:
        client = self._get(key)

        def _do() -> str:
            return client.ask(query)

        text = await asyncio.to_thread(_do) or ""
        # SimpleMem returns a string; split into chunks scored by recency-as-1.0.
        chunks = [c.strip() for c in text.split(";") if c.strip()]
        return [Memory(text=c, score=1.0) for c in chunks[:k]]

    async def reset(self, key: MemKey, scope: ResetScope = "session") -> None:
        # SimpleMem doesn't expose a clean delete API in v0.x; drop the in-memory handle
        # and let the storage_dir purger handle disk cleanup at the registry layer.
        if scope == "all":
            self._clients.clear()
        elif scope == "save":
            for k in list(self._clients):
                if k[0] == key[0] and k[1] == key[1]:
                    self._clients.pop(k, None)
        else:
            self._clients.pop(key, None)
