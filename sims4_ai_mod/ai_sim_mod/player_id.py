# Python 3.7. Resolves a stable, opaque player_id for SimAI.
# Lookup order: $SIMAI_PLAYER_ID env var, ~/.simai/player_id file, generate UUID.
import os
import uuid
from pathlib import Path

_PREFIX = "player-"
_cached = None  # module-level cache for process lifetime


def _path():
    return Path.home() / ".simai" / "player_id"


def get_player_id():
    global _cached
    if _cached is not None:
        return _cached
    env = os.environ.get("SIMAI_PLAYER_ID")
    if env:
        _cached = env
        return _cached
    p = _path()
    if p.exists():
        try:
            val = p.read_text().strip()
            if val:
                _cached = val
                return _cached
        except OSError:
            pass
    new_id = _PREFIX + uuid.uuid4().hex
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(new_id)
        try:
            os.chmod(str(p), 0o600)
        except OSError:
            pass
    except OSError:
        # Read-only fs etc — don't crash the mod, just use in-memory id.
        pass
    _cached = new_id
    return _cached


def _reset_for_tests():
    """Test helper — drop the module-level cache so each test starts clean."""
    global _cached
    _cached = None
