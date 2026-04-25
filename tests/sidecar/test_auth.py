from pathlib import Path

import pytest

from simai_sidecar.auth import generate_token, read_port, read_token, verify_token, write_port
from simai_sidecar.errors import AuthError


def test_generate_token_writes_file_with_restricted_perms(tmp_simai_home: Path):
    token = generate_token()
    path = tmp_simai_home / "token"
    assert path.exists()
    assert path.read_text().strip() == token
    assert len(token) >= 32
    # POSIX-only permission check; Windows skipped automatically by Path.stat behavior
    import os
    import stat
    if os.name == "posix":
        mode = stat.S_IMODE(path.stat().st_mode)
        assert mode == 0o600


def test_read_token_round_trip(tmp_simai_home: Path):
    assert tmp_simai_home.exists()
    token = generate_token()
    assert read_token() == token


def test_read_token_missing_raises(tmp_simai_home: Path):
    assert tmp_simai_home.exists()
    with pytest.raises(AuthError):
        read_token()


def test_verify_token_constant_time_compare():
    assert verify_token("abc", "abc") is True
    assert verify_token("abc", "abd") is False
    assert verify_token("abc", "") is False


def test_port_round_trip(tmp_simai_home: Path):
    assert tmp_simai_home.exists()
    write_port(8770)
    assert read_port() == 8770
