"""Local-only shared-secret authentication for the .ts4script ↔ sidecar link."""
from __future__ import annotations

import hmac
import os
import secrets
from pathlib import Path

from .config import get_simai_home
from .errors import AuthError

TOKEN_FILE = "token"
PORT_FILE = "port"


def _token_path() -> Path:
    return get_simai_home() / TOKEN_FILE


def _port_path() -> Path:
    return get_simai_home() / PORT_FILE


def generate_token() -> str:
    """Generate a 32-byte URL-safe token, write to ~/.simai/token, return the value."""
    home = get_simai_home()
    home.mkdir(parents=True, exist_ok=True)
    token = secrets.token_urlsafe(32)
    path = _token_path()
    path.write_text(token)
    if os.name == "posix":
        path.chmod(0o600)
    return token


def read_token() -> str:
    path = _token_path()
    if not path.exists():
        raise AuthError(
            f"no token at {path}",
            hint="run `simai-sidecar init` to generate one",
        )
    return path.read_text().strip()


def verify_token(provided: str, expected: str) -> bool:
    """Constant-time comparison."""
    return hmac.compare_digest(provided.encode("utf-8"), expected.encode("utf-8"))


def write_port(port: int) -> None:
    _port_path().write_text(str(port))


def read_port() -> int:
    return int(_port_path().read_text().strip())
