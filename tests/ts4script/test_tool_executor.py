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


def test_queue_interaction_with_real_affordance_succeeds(monkeypatch):
    _stub_sims_modules(monkeypatch)
    services_mod = sys.modules["services"]

    # Add an affordance manager that returns a stub class
    class _FakeAffordance:
        pass
    _FakeAffordance.__name__ = "EatHereSuperInteraction"

    class _FakeAffordanceMgr:
        def get(self, key):
            return _FakeAffordance if key in ("eat", "siminfo_eat", "interaction_eat") else None
    services_mod.affordance_manager = lambda: _FakeAffordanceMgr()

    # current_zone returns a lot whose objects include a "fridge"
    class _Fridge:
        __class__ = type("FridgeObject", (), {})
    fridge = _Fridge()

    class _Lot:
        def get_objects_with_definition_id(self):
            return [fridge]

    class _Zone:
        lot = _Lot()
    services_mod.current_zone = lambda: _Zone()

    # Stub a Sim instance with push_super_affordance
    pushed = {"calls": []}

    class _SimInstance:
        def push_super_affordance(self, aff, target, _x):
            pushed["calls"].append((aff, target))

    sim_instance = _SimInstance()
    sim_info = type("SI", (), {
        "first_name": "Bella", "last_name": "Goth", "sim_id": 1234,
        "get_sim_instance": staticmethod(lambda: sim_instance),
        "trait_tracker": type("T", (), {"equipped_traits": []})(),
        "commodity_tracker": None, "skill_tracker": None,
        "career_tracker": None, "relationship_tracker": None,
        "household": None,
        "get_mood": staticmethod(lambda: None),
        "get_mood_intensity": staticmethod(lambda: 0),
    })()

    import importlib

    import ai_sim_mod.tool_executor as te
    importlib.reload(te)

    out = te.execute("queue_interaction", {"kind": "eat", "target": "fridge"}, sim_info=sim_info)
    assert out["status"] == "queued"
    assert out["real_affordance"] == "EatHereSuperInteraction"
    assert len(pushed["calls"]) == 1


def test_queue_interaction_falls_back_to_notification_on_lookup_miss(monkeypatch):
    _stub_sims_modules(monkeypatch)
    # No affordance_manager attribute → lookup misses, fallback fires.
    sim_info = _make_active_sim()

    import importlib

    import ai_sim_mod.tool_executor as te
    importlib.reload(te)

    out = te.execute("queue_interaction", {"kind": "weird_unknown_kind"}, sim_info=sim_info)
    assert out["status"] == "proposed_only"
    assert "warning" in out


def test_cancel_current_cancels_running(monkeypatch):
    _stub_sims_modules(monkeypatch)

    cancelled = {"called": False}

    class _Running:
        def cancel(self, finishing_type=None, cancel_reason_msg=""):
            _ = finishing_type, cancel_reason_msg
            cancelled["called"] = True

    class _Queue:
        running = _Running()

    class _SimInstance:
        queue = _Queue()

    sim_instance = _SimInstance()
    sim_info = type("SI", (), {
        "first_name": "Bella", "last_name": "Goth", "sim_id": 1234,
        "get_sim_instance": staticmethod(lambda: sim_instance),
        "trait_tracker": type("T", (), {"equipped_traits": []})(),
        "commodity_tracker": None, "skill_tracker": None,
        "career_tracker": None, "relationship_tracker": None,
        "household": None,
        "get_mood": staticmethod(lambda: None),
        "get_mood_intensity": staticmethod(lambda: 0),
    })()

    import importlib

    import ai_sim_mod.tool_executor as te
    importlib.reload(te)

    out = te.execute("cancel_current", {}, sim_info=sim_info)
    assert out["status"] == "cancelled"
    assert cancelled["called"] is True
