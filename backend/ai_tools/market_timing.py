"""
Timing marché : pente sur l'historique récent (régression linéaire 2–3 points),
et garde « contradiction de clôture » (ne pas chasser une cote effondrée vs fair value).
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple


def _parse_ts(raw: Any) -> float:
    s = str(raw).replace("Z", "+00:00")
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.timestamp()


def parse_history_series(history: List[dict], key: str) -> List[Tuple[float, float]]:
    """Derniers points (time, cote) pour h | d | a."""
    pts: List[Tuple[float, float]] = []
    for e in history[-12:]:
        try:
            raw_t = e.get("time") or e.get("timestamp")
            if raw_t is None:
                continue
            ts = _parse_ts(raw_t)
            odds = e.get("odds") or {}
            v = float(odds.get(key) or 0)
            if v > 1.01:
                pts.append((ts, v))
        except Exception:
            continue
    return pts[-3:]


def linear_slope_decimal_per_hour(points: List[Tuple[float, float]]) -> Optional[float]:
    if len(points) < 2:
        return None
    t0, o0 = points[0]
    t1, o1 = points[-1]
    dt_hours = (t1 - t0) / 3600.0
    if dt_hours <= 1e-9:
        return None
    return (o1 - o0) / dt_hours


def extrapolate_odd_next_step(
    points: List[Tuple[float, float]], step_hours: float = 0.5
) -> Optional[float]:
    """Extrapolation courte (ex. +30 min si step_hours=0.5). Pente = dernier segment."""
    slope = linear_slope_decimal_per_hour(points)
    if slope is None or not points:
        return None
    _, last_o = points[-1]
    pred = last_o + slope * step_hours
    return pred if pred > 1.01 else None


def enrich_steamer_dict(
    steamer_data: Dict[str, Any],
    history: List[dict],
    curr_h: float,
    curr_d: float,
    curr_a: float,
) -> None:
    """Ajoute velocity_*_per_hr et extrapolated_odd_30m_* (in-place)."""
    for side, key, _cur in [
        ("home", "h", curr_h),
        ("draw", "d", curr_d),
        ("away", "a", curr_a),
    ]:
        pts = parse_history_series(history, key)
        slope = linear_slope_decimal_per_hour(pts)
        pred = extrapolate_odd_next_step(pts, 0.5)
        steamer_data[f"velocity_{side}_per_hr"] = round(slope, 6) if slope is not None else None
        steamer_data[f"extrapolated_odd_30m_{side}"] = round(pred, 4) if pred is not None else None


def chase_price_flags(
    p_home: float,
    p_draw: float,
    p_away: float,
    open_h: float,
    open_d: float,
    open_a: float,
    cur_h: float,
    cur_d: float,
    cur_a: float,
    move_threshold: float = 0.10,
) -> Dict[str, Any]:
    """
    Ne pas chasser : forte baisse de cote vs ouverture ET cote actuelle sous la fair (1/p).
    Les syndicats ont déjà consommé une partie de la value.
    """
    out: Dict[str, Any] = {
        "do_not_chase_home": False,
        "do_not_chase_draw": False,
        "do_not_chase_away": False,
        "notes": [],
    }
    sides = [
        ("home", p_home, open_h, cur_h, "do_not_chase_home"),
        ("draw", p_draw, open_d, cur_d, "do_not_chase_draw"),
        ("away", p_away, open_a, cur_a, "do_not_chase_away"),
    ]
    for name, p, op, cur, outkey in sides:
        if p <= 0 or op <= 1.01 or cur <= 1.01:
            continue
        fair = 1.0 / p
        drop_frac = (op - cur) / op if op else 0.0
        if drop_frac >= move_threshold and cur < fair * 0.99:
            out[outkey] = True
            out["notes"].append(
                f"{name}: effondrement vs open; cote {cur:.2f} < fair modèle {fair:.2f}"
            )
    return out
