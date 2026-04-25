"""Append-only JSONL audit log for tool executions."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any


class AuditLogger:
    def __init__(self, path: Path, enabled: bool = True) -> None:
        self.path = Path(path).expanduser()
        self.enabled = enabled
        if self.enabled:
            self.path.parent.mkdir(parents=True, exist_ok=True)

    def log(
        self,
        *,
        request_id: str,
        scope: tuple[str, str, str],
        autonomy: str,
        tool: str,
        args: dict[str, Any],
        result: Any,
    ) -> None:
        if not self.enabled:
            return
        entry = {
            "ts": time.time(),
            "request_id": request_id,
            "scope": {"player_id": scope[0], "save_id": scope[1], "sim_id": scope[2]},
            "autonomy": autonomy,
            "tool": tool,
            "args": args,
            "result": result,
        }
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, default=str) + "\n")
