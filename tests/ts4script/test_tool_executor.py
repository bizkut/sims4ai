"""Tool executor unit tests (Python 3.7-compatible code path)."""
from __future__ import annotations

import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sims4_ai_mod"))


def _make_active_sim():
    return type("SI", (), {
        "first_name": "Bella",
        "last_name": "Goth",
        "age": "Adult",
        "sim_id": 1234,
        "trait_tracker": type("T", (), {"equipped_traits": []})(),
        "commodity_tracker": None,
        "skill_tracker": None,
        "career_tracker": None,
        "relationship_tracker": None,
        "household": None,
        "get_mood": staticmethod(lambda: None),
        "get_mood_intensity": staticmethod(lambda: 0),
        "get_sim_instance": staticmethod(lambda: None),
    })()


def _stub_sims_modules(monkeypatch):
    services = types.ModuleType("services")
    monkeypatch.setitem(sys.modules, "services", services)
    monkeypatch.setitem(sys.modules, "sims", types.ModuleType("sims"))
    sims_sim_info = types.ModuleType("sims.sim_info")
    sims_sim_info.SimInfo = type("SI", (), {})
    monkeypatch.setitem(sys.modules, "sims.sim_info", sims_sim_info)
    monkeypatch.setitem(sys.modules, "statistics", types.ModuleType("statistics"))
    statistics_commodity = types.ModuleType("statistics.commodity")
    statistics_commodity.Commodity = type("C", (), {})
    monkeypatch.setitem(sys.modules, "statistics.commodity", statistics_commodity)


def test_get_needs_returns_dict(monkeypatch):
    _stub_sims_modules(monkeypatch)
    import importlib

    import ai_sim_mod.tool_executor as te
    importlib.reload(te)

    sim_info = _make_active_sim()
    out = te.execute("get_needs", {}, sim_info=sim_info)
    assert isinstance(out, dict)


def test_propose_action_returns_status(monkeypatch):
    _stub_sims_modules(monkeypatch)
    import importlib

    import ai_sim_mod.tool_executor as te
    importlib.reload(te)

    sim_info = _make_active_sim()
    out = te.execute("propose_action", {"kind": "eat", "reason": "hungry"}, sim_info=sim_info)
    assert out.get("status") in ("proposed", "shown")


def test_unknown_tool_returns_error(monkeypatch):
    _stub_sims_modules(monkeypatch)
    import importlib

    import ai_sim_mod.tool_executor as te
    importlib.reload(te)

    sim_info = _make_active_sim()
    out = te.execute("nope", {}, sim_info=sim_info)
    assert "error" in out
