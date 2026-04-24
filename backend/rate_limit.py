"""
Rate limiting léger en mémoire (par IP + préfixe de route). Thread-safe.
Désactiver : RATE_LIMIT_DISABLED=1
"""
from __future__ import annotations

import os
import time
from collections import defaultdict
from threading import Lock
from typing import Dict, List


def _env_int(name: str, default: int) -> int:
    try:
        v = int(os.getenv(name, str(default)))
        return max(1, v)
    except ValueError:
        return default


class SlidingWindowLimiter:
    def __init__(self) -> None:
        self._hits: Dict[str, List[float]] = defaultdict(list)
        self._lock = Lock()

    def allow(self, key: str, max_requests: int, window_sec: float) -> bool:
        now = time.monotonic()
        cutoff = now - window_sec
        with self._lock:
            ts = self._hits[key]
            ts[:] = [t for t in ts if t > cutoff]
            if len(ts) >= max_requests:
                return False
            ts.append(now)
            return True


_GLOBAL = SlidingWindowLimiter()


def rate_limit_disabled() -> bool:
    return os.getenv("RATE_LIMIT_DISABLED", "").lower() in ("1", "true", "yes", "on")


def client_key(request) -> str:
    """IP client (X-Forwarded-For si présent)."""
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()[:64] or "unknown"
    if request.client and request.client.host:
        return str(request.client.host)[:64]
    return "unknown"


def check_refresh_post(ip: str) -> bool:
    if rate_limit_disabled():
        return True
    n = _env_int("RATE_LIMIT_POST_REFRESH_PER_MIN", 12)
    return _GLOBAL.allow(f"post:refresh:{ip}", n, 60.0)


def check_analyze_get(ip: str) -> bool:
    if rate_limit_disabled():
        return True
    n = _env_int("RATE_LIMIT_GET_ANALYZE_PER_MIN", 60)
    return _GLOBAL.allow(f"get:analyze:{ip}", n, 60.0)


def check_matches_get(ip: str) -> bool:
    if rate_limit_disabled():
        return True
    n = _env_int("RATE_LIMIT_GET_MATCHES_PER_MIN", 240)
    return _GLOBAL.allow(f"get:matches:{ip}", n, 60.0)
