import os

import rate_limit as rl


def test_sliding_window_allows_then_blocks(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_DISABLED", "0")
    lim = rl.SlidingWindowLimiter()
    assert lim.allow("k", 3, 60.0) is True
    assert lim.allow("k", 3, 60.0) is True
    assert lim.allow("k", 3, 60.0) is True
    assert lim.allow("k", 3, 60.0) is False


def test_rate_limit_disabled_respects_env(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_DISABLED", "1")
    assert rl.rate_limit_disabled() is True
    monkeypatch.setenv("RATE_LIMIT_DISABLED", "0")
    assert rl.rate_limit_disabled() is False
