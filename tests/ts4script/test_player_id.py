"""Tests for the in-game player_id resolver (Python 3.7-compatible module)."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sims4_ai_mod"))

UUID_PATTERN = re.compile(r"^player-[0-9a-f]{32}$")


@pytest.fixture
def player_id_module(monkeypatch, tmp_path):
    """Reload the module fresh per test with HOME stubbed and env scrubbed."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("SIMAI_PLAYER_ID", raising=False)
    import importlib

    import ai_sim_mod.player_id as pid
    importlib.reload(pid)
    pid._reset_for_tests()
    return pid


def test_generates_and_persists(tmp_path, player_id_module):
    pid = player_id_module
    val = pid.get_player_id()
    assert UUID_PATTERN.match(val), val
    f = tmp_path / ".simai" / "player_id"
    assert f.exists()
    assert f.read_text().strip() == val
    pid._reset_for_tests()
    assert pid.get_player_id() == val


def test_reads_existing_file(tmp_path, player_id_module):
    pid = player_id_module
    f = tmp_path / ".simai" / "player_id"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("player-deadbeef")
    assert pid.get_player_id() == "player-deadbeef"


def test_env_override_wins(tmp_path, monkeypatch, player_id_module):
    pid = player_id_module
    f = tmp_path / ".simai" / "player_id"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("player-from-file")
    monkeypatch.setenv("SIMAI_PLAYER_ID", "player-override")
    pid._reset_for_tests()
    assert pid.get_player_id() == "player-override"


def test_empty_env_var_falls_through(tmp_path, monkeypatch, player_id_module):
    pid = player_id_module
    monkeypatch.setenv("SIMAI_PLAYER_ID", "")
    pid._reset_for_tests()
    val = pid.get_player_id()
    assert UUID_PATTERN.match(val), val


def test_corrupted_empty_file_regenerates(tmp_path, player_id_module):
    pid = player_id_module
    f = tmp_path / ".simai" / "player_id"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("")
    val = pid.get_player_id()
    assert UUID_PATTERN.match(val), val
    assert f.read_text().strip() == val


def test_caches_in_process(tmp_path, player_id_module):
    pid = player_id_module
    val1 = pid.get_player_id()
    f = tmp_path / ".simai" / "player_id"
    f.unlink()  # cache should ignore missing file
    val2 = pid.get_player_id()
    assert val1 == val2
