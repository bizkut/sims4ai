"""Network helpers — port discovery."""
from __future__ import annotations

import socket


def find_available_port(preferred: int, max_tries: int = 11, host: str = "127.0.0.1") -> int:
    """Return the lowest free port in [preferred, preferred+max_tries). Raises OSError if none free."""
    for port in range(preferred, preferred + max_tries):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.bind((host, port))
        except OSError:
            continue
        finally:
            s.close()
        return port
    raise OSError(f"no available port in [{preferred}, {preferred + max_tries})")
