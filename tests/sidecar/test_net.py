import socket

import pytest

from simai_sidecar.net import find_available_port


def test_find_returns_preferred_when_free():
    # Pick a high random port that's almost certainly free
    port = find_available_port(54321, max_tries=1)
    assert port == 54321


def test_find_walks_upward_when_preferred_taken():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    s.listen(1)
    busy = s.getsockname()[1]
    try:
        port = find_available_port(busy, max_tries=10)
        assert port != busy
        assert busy < port <= busy + 10
    finally:
        s.close()


def test_find_raises_when_all_taken():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    s.listen(1)
    busy = s.getsockname()[1]
    try:
        with pytest.raises(OSError):
            find_available_port(busy, max_tries=1)
    finally:
        s.close()
