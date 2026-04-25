"""Tests for the structured sim-context collector. Heavy mocking of Sims 4 APIs."""
from __future__ import annotations

import importlib
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sims4_ai_mod"))


@pytest.fixture
def fake_sims4(monkeypatch):
    """Stub the sims4-only modules so sim_context can be imported on host Python."""
    services = types.ModuleType("services")
    sims4 = types.ModuleType("sims4")
    sims4_resources = types.ModuleType("sims4.resources")
    sims_pkg = types.ModuleType("sims")
    sims_sim_info = types.ModuleType("sims.sim_info")
    statistics_pkg = types.ModuleType("statistics")
    statistics_commodity = types.ModuleType("statistics.commodity")

    class _SimInfo:
        pass

    sims_sim_info.SimInfo = _SimInfo

    class _Commodity:
        pass

    statistics_commodity.Commodity = _Commodity

    monkeypatch.setitem(sys.modules, "services", services)
    monkeypatch.setitem(sys.modules, "sims4", sims4)
    monkeypatch.setitem(sys.modules, "sims4.resources", sims4_resources)
    monkeypatch.setitem(sys.modules, "sims", sims_pkg)
    monkeypatch.setitem(sys.modules, "sims.sim_info", sims_sim_info)
    monkeypatch.setitem(sys.modules, "statistics", statistics_pkg)
    monkeypatch.setitem(sys.modules, "statistics.commodity", statistics_commodity)


def test_build_context_dict_has_required_keys(fake_sims4):
    assert fake_sims4 is None  # fixture returns None; we just need the side effect

    import ai_sim_mod.sim_context as sc
    importlib.reload(sc)

    sim_info = type(
        "SI",
        (),
        {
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
        },
    )()

    ctx = sc.build_context_dict(sim_info)
    assert ctx["sim_name"] == "Bella Goth"
    assert ctx["sim_id"] == 1234
    assert ctx["age"] == "Adult"
    assert ctx["mood"]["name"] == "Neutral"
    assert isinstance(ctx["needs"], dict)
    assert isinstance(ctx["traits"], list)
    assert isinstance(ctx["queued_actions"], list)
    assert "current_action" in ctx
