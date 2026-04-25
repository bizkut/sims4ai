import time

from simai_sidecar.tools.player_lock import PlayerActionLock


def test_lock_starts_inactive():
    lock = PlayerActionLock(window_s=10)
    assert lock.is_locked(("p", "s", "1")) is False


def test_record_engages_lock():
    lock = PlayerActionLock(window_s=10)
    key = ("p", "s", "1")
    lock.record_player_action(key)
    assert lock.is_locked(key) is True


def test_lock_expires(monkeypatch):
    now = [100.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    lock = PlayerActionLock(window_s=10)
    key = ("p", "s", "1")
    lock.record_player_action(key)
    assert lock.is_locked(key) is True
    now[0] += 11
    assert lock.is_locked(key) is False


def test_isolated_per_key():
    lock = PlayerActionLock(window_s=10)
    lock.record_player_action(("p", "s", "1"))
    assert lock.is_locked(("p", "s", "2")) is False
