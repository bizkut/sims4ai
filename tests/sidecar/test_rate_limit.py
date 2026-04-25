import time

from simai_sidecar.tools.rate_limit import RateLimiter


def test_allows_under_limit():
    rl = RateLimiter(rate_per_min=6)
    key = ("p", "s", "1")
    for _ in range(6):
        assert rl.allow(key) is True


def test_rejects_over_limit():
    rl = RateLimiter(rate_per_min=3)
    key = ("p", "s", "1")
    for _ in range(3):
        assert rl.allow(key) is True
    assert rl.allow(key) is False


def test_window_resets_over_time(monkeypatch):
    now = [0.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    rl = RateLimiter(rate_per_min=2, window_s=1.0)
    k = ("p", "s", "1")
    assert rl.allow(k)
    assert rl.allow(k)
    assert rl.allow(k) is False
    now[0] += 1.5
    assert rl.allow(k) is True


def test_isolated_per_key():
    rl = RateLimiter(rate_per_min=1)
    rl.allow(("p", "s", "1"))
    assert rl.allow(("p", "s", "1")) is False
    assert rl.allow(("p", "s", "2")) is True


def test_zero_rate_disables():
    rl = RateLimiter(rate_per_min=0)
    assert rl.allow(("p", "s", "1")) is True   # 0 = unlimited (off / observe levels)
