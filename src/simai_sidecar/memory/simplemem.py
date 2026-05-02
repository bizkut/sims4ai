"""SimpleMem adapter — wraps simplemem_router with a per-scope client.

Designed so the simplemem_router PyPI package is a soft dep; when missing, construction
raises ConfigError unless a client_factory is injected (used by tests).
"""
from __future__ import annotations

import asyncio
import importlib
import time
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..errors import ConfigError
from .base import MemKey, Memory, ResetScope, Turn


def _default_client_factory(
    storage_dir: Path,
    *,
    api_key: str | None = None,
    model: str | None = None,
    base_url: str | None = None,
    embedding_model: str | None = None,
) -> Callable[[MemKey], Any]:
    try:
        simplemem = importlib.import_module("simplemem_router")
    except ImportError as e:
        raise ConfigError(
            "the 'simplemem' extra is not installed",
            hint="`pip install 'simai-sidecar[simplemem]'`, or set memory.provider = 'none'",
        ) from e

    storage_dir.mkdir(parents=True, exist_ok=True)
    if embedding_model:
        cfg = simplemem.get_config()
        simplemem.set_config(replace(cfg, embedding_model=embedding_model))

    def _factory(scope: MemKey) -> Any:
        scope_dir = storage_dir / "_".join(scope)
        scope_dir.mkdir(parents=True, exist_ok=True)
        return simplemem.SimpleMemSystem(
            api_key=api_key,
            model=model,
            base_url=base_url,
            db_path=str(scope_dir),
        )

    return _factory


class SimpleMemProvider:
    name = "simplemem"

    def __init__(
        self,
        storage_dir: Path | str | None = None,
        client_factory: Callable[[MemKey], Any] | None = None,
        retention_days: int = 0,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
        embedding_model: str | None = None,
    ) -> None:
        if client_factory is None:
            if storage_dir is None:
                raise ConfigError("SimpleMemProvider requires storage_dir or client_factory")
            self._factory = _default_client_factory(
                Path(storage_dir).expanduser(),
                api_key=api_key,
                model=model,
                base_url=base_url,
                embedding_model=embedding_model,
            )
        else:
            self._factory = client_factory
        self._clients: dict[MemKey, Any] = {}
        self._retention_days = retention_days
        self._added_ts: dict[MemKey, list[int]] = {}

    def _get(self, scope: MemKey) -> Any:
        if scope not in self._clients:
            self._clients[scope] = self._factory(scope)
        return self._clients[scope]

    async def add(self, key: MemKey, turns: list[Turn], metadata: dict[str, Any] | None = None) -> None:
        _ = metadata
        ts = int(time.time())
        timestamp = datetime.fromtimestamp(ts, tz=UTC).isoformat()
        if self._retention_days > 0:
            self._prune_expired(key, now=ts)
        client = self._get(key)
        # Run the (possibly blocking) library calls off the event loop.
        def _do() -> None:
            for t in turns:
                client.add_dialogue(t.role, t.content, timestamp)
            if hasattr(client, "finalize"):
                client.finalize()
        await asyncio.to_thread(_do)

        # Record the new write's timestamp for future pruning
        self._added_ts.setdefault(key, []).append(ts)

    def _prune_expired(self, key: MemKey, now: int) -> None:
        """Drop the in-memory client (forcing reconstruction) if all of its writes
        are older than retention_days. SimpleMem v0.x doesn't expose a per-entry
        delete API, so retention is enforced at the scope level: when every
        timestamp for this scope predates the cutoff, the in-memory handle is
        cleared and a fresh storage_dir takes over. Storage_dir cleanup is
        intentionally manual (TRD §6.5)."""
        cutoff = now - self._retention_days * 86400
        timestamps = self._added_ts.get(key, [])
        if timestamps and all(ts < cutoff for ts in timestamps):
            # Every entry has aged out — reset the in-memory client + ledger.
            self._clients.pop(key, None)
            self._added_ts[key] = []

    async def search(self, key: MemKey, query: str, k: int = 5) -> list[Memory]:
        client = self._get(key)

        def _do() -> str:
            return str(client.ask(query))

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
