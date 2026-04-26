"""Append-only JSONL audit log for tool executions, with rotation."""
from __future__ import annotations

import json
import logging
import logging.handlers
import time
from pathlib import Path
from typing import Any


class AuditLogger:
    def __init__(
        self,
        path: Path,
        enabled: bool = True,
        max_bytes: int = 10 * 1024 * 1024,
        keep_files: int = 5,
    ) -> None:
        self.path = Path(path).expanduser()
        self.enabled = enabled
        self._logger = logging.getLogger(f"simai_sidecar.audit.{id(self)}")
        self._logger.setLevel(logging.INFO)
        self._logger.propagate = False
        # Wipe inherited handlers — we own this logger instance
        for h in list(self._logger.handlers):
            self._logger.removeHandler(h)
        if enabled:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            handler = logging.handlers.RotatingFileHandler(
                self.path,
                maxBytes=max_bytes,
                backupCount=keep_files,
                encoding="utf-8",
            )
            handler.setFormatter(logging.Formatter("%(message)s"))
            self._logger.addHandler(handler)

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
        self._logger.info(json.dumps(entry, default=str))
