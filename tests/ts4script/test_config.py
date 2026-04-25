"""Tests for the in-game config loader. Runs under host Python but emulates 3.7 constraints."""
import sys
from pathlib import Path

# Make the in-game package importable from tests
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sims4_ai_mod"))

import importlib  # noqa: E402

import ai_sim_mod.config as cfg_mod  # noqa: E402


def test_default_sidecar_url():
    importlib.reload(cfg_mod)
    assert cfg_mod.DEFAULT_BASE_URL.startswith("http://127.0.0.1:")
    assert cfg_mod.TIMEOUT_S > 0


def test_no_api_key_in_config():
    importlib.reload(cfg_mod)
    # The legacy v0.1 config exposed API_KEY/MODEL/BASE_PERSONALITY at module level.
    # The new config must not.
    for forbidden in ("API_KEY", "MODEL", "BASE_PERSONALITY", "API_URL", "MAX_TOKENS"):
        assert not hasattr(cfg_mod, forbidden), f"{forbidden} should be removed in v1"


def test_default_simai_home_resolution(monkeypatch, tmp_path):
    monkeypatch.setenv("SIMAI_HOME", str(tmp_path))
    importlib.reload(cfg_mod)
    assert cfg_mod.simai_home() == tmp_path


def test_simai_home_default_is_user_home(monkeypatch):
    monkeypatch.delenv("SIMAI_HOME", raising=False)
    importlib.reload(cfg_mod)
    home = cfg_mod.simai_home()
    assert str(home).endswith(".simai")
