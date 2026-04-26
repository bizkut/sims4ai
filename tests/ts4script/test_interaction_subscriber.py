"""Tests for interaction_subscriber.install() — verifies the hook is wired
correctly when sims.sim.Sim is importable, and silently no-ops otherwise."""
from __future__ import annotations

import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sims4_ai_mod"))


def _stub_sims4_with_pushable_sim(monkeypatch):
    """Build a stub `sims.sim.Sim` class with a real push_super_affordance method."""
    sims_pkg = types.ModuleType("sims")
    sims_sim = types.ModuleType("sims.sim")
    sims_sim_info = types.ModuleType("sims.sim_info")
    interactions_pkg = types.ModuleType("interactions")
    interactions_context = types.ModuleType("interactions.context")

    pushed = []

    class _SimInfo:
        first_name = "Bella"
        last_name = "Goth"
        sim_id = 1234

    class _Sim:
        sim_info = _SimInfo()

        def push_super_affordance(self, aff, target, ctx, **kwargs):
            pushed.append((aff, target, ctx, kwargs))

    sims_sim.Sim = _Sim
    sims_sim_info.SimInfo = _SimInfo

    class _Source:
        USER = 0
        PIE_MENU = 1
        GET_TO_WORK = 2
        AUTONOMOUS = 3
    interactions_context.InteractionSource = _Source

    monkeypatch.setitem(sys.modules, "sims", sims_pkg)
    monkeypatch.setitem(sys.modules, "sims.sim", sims_sim)
    monkeypatch.setitem(sys.modules, "sims.sim_info", sims_sim_info)
    monkeypatch.setitem(sys.modules, "interactions", interactions_pkg)
    monkeypatch.setitem(sys.modules, "interactions.context", interactions_context)
    return _Sim, _Source, pushed


def test_install_returns_false_when_sims_sim_missing(monkeypatch):
    monkeypatch.delitem(sys.modules, "sims.sim", raising=False)
    monkeypatch.delitem(sys.modules, "sims", raising=False)

    import importlib

    import ai_sim_mod.interaction_subscriber as sub
    importlib.reload(sub)
    sub.reset_for_test()

    callbacks = []
    ok = sub.install(lambda si: callbacks.append(si))
    assert ok is False
    assert sub.is_installed() is False


def test_install_wraps_push_and_fires_on_user_source(monkeypatch):
    sim_cls, source_cls, pushed = _stub_sims4_with_pushable_sim(monkeypatch)

    import importlib

    import ai_sim_mod.interaction_subscriber as sub
    importlib.reload(sub)
    sub.reset_for_test()

    callbacks = []
    ok = sub.install(lambda si: callbacks.append(si))
    assert ok is True

    # User-initiated push: callback fires
    sim = sim_cls()
    ctx = type("Ctx", (), {"source": source_cls.USER})()
    sim.push_super_affordance("aff_eat", "fridge", ctx)
    assert len(callbacks) == 1
    assert callbacks[0].first_name == "Bella"
    # Original push still ran
    assert pushed == [("aff_eat", "fridge", ctx, {})]


def test_install_does_not_fire_on_autonomous_source(monkeypatch):
    sim_cls, source_cls, pushed = _stub_sims4_with_pushable_sim(monkeypatch)

    import importlib

    import ai_sim_mod.interaction_subscriber as sub
    importlib.reload(sub)
    sub.reset_for_test()

    callbacks = []
    sub.install(lambda si: callbacks.append(si))

    sim = sim_cls()
    ctx = type("Ctx", (), {"source": source_cls.AUTONOMOUS})()
    sim.push_super_affordance("aff_eat", "fridge", ctx)
    assert callbacks == []
    assert pushed == [("aff_eat", "fridge", ctx, {})]


def test_install_is_idempotent(monkeypatch):
    _sim_cls, _source_cls, _pushed = _stub_sims4_with_pushable_sim(monkeypatch)

    import importlib

    import ai_sim_mod.interaction_subscriber as sub
    importlib.reload(sub)
    sub.reset_for_test()

    sub.install(lambda si: None)
    assert sub.is_installed() is True
    # Second install returns True without re-wrapping
    assert sub.install(lambda si: None) is True
