"""Logging configuration: rotating file + stdout."""
from __future__ import annotations

import logging
import logging.handlers
from pathlib import Path

from ..config import LoggingConfig


def configure_logging(cfg: LoggingConfig) -> None:
    root = logging.getLogger()
    root.setLevel(cfg.level)
    # Wipe existing handlers so tests can reconfigure cleanly.
    for h in list(root.handlers):
        root.removeHandler(h)

    fmt = logging.Formatter(
        "%(asctime)s %(levelname)-5s %(name)s %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%SZ",
    )
    fmt.converter = __import__("time").gmtime

    log_path = Path(cfg.file).expanduser()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    file_handler = logging.handlers.RotatingFileHandler(
        log_path,
        maxBytes=cfg.rotation_mb * 1024 * 1024,
        backupCount=cfg.keep_files,
        encoding="utf-8",
    )
    file_handler.setFormatter(fmt)
    root.addHandler(file_handler)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(fmt)
    root.addHandler(stream_handler)

    # Full prompt/response logging is intentionally opt-in: these records can
    # contain player text, Sim context, memories, tool results, and model output.
    logging.getLogger("simai_sidecar.llm.io").disabled = not cfg.audit_llm_io
