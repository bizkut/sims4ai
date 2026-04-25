# ============================================================
#  SimAI in-game config (Python 3.7, stdlib only)
#
#  No API keys, no model names, no personality prompts live here
#  in v1 — they all moved to the host-side sidecar (~/.simai/sidecar.toml).
#  This file only knows: where to find the sidecar, and how long to wait.
# ============================================================

import os

DEFAULT_BASE_URL = "http://127.0.0.1:8765"
TIMEOUT_S = 25  # ts4script waits up to 25s; sidecar enforces per-provider timeouts internally
USER_AGENT = "ts4script/1.0"


def simai_home():
    """Return the directory holding `token` and `port` files written by the sidecar.

    Falls back to ~/.simai when SIMAI_HOME is not set.
    """
    raw = os.environ.get("SIMAI_HOME")
    if raw:
        return _path(raw)
    return _path(os.path.expanduser("~/.simai"))


def _path(raw):
    # Local helper to avoid importing pathlib in case Sims' stdlib quirk surfaces
    from pathlib import Path
    return Path(raw)
