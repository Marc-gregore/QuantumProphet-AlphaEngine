"""
Mouvement de cotes 1X2 : ouverture (steamer DB) vs cotes actuelles — proxy CLV / vig.
"""
from __future__ import annotations

from typing import Any, Dict, Optional


def _pct_move_vs_current(open_o: float, cur_o: float) -> Optional[float]:
    """% = (open/current - 1)*100 : positif si la cote a baissé (marché renforce ce résultat)."""
    if open_o <= 1.01 or cur_o <= 1.01:
        return None
    return round((open_o / cur_o - 1.0) * 100.0, 2)


def build_opening_vs_current_1x2(
    steamer_entry: Optional[Dict[str, Any]],
    best_odds: Optional[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    if not steamer_entry or not best_odds:
        return None

    def fget(d: dict, k: str) -> float:
        try:
            v = d.get(k)
            return float(v) if v is not None else 0.0
        except (TypeError, ValueError):
            return 0.0

    oh = fget(steamer_entry, "open_home")
    od_ = fget(steamer_entry, "open_draw")
    oa = fget(steamer_entry, "open_away")

    ch = fget(best_odds, "home_win")
    cd = fget(best_odds, "draw")
    ca = fget(best_odds, "away_win")

    if max(oh, od_, oa) <= 1.01:
        return None

    out: Dict[str, Any] = {
        "open": {
            "home_win": oh if oh > 1.01 else None,
            "draw": od_ if od_ > 1.01 else None,
            "away_win": oa if oa > 1.01 else None,
        },
        "current": {
            "home_win": ch if ch > 1.01 else None,
            "draw": cd if cd > 1.01 else None,
            "away_win": ca if ca > 1.01 else None,
        },
        "pct_vs_open": {
            "home_win": _pct_move_vs_current(oh, ch),
            "draw": _pct_move_vs_current(od_, cd),
            "away_win": _pct_move_vs_current(oa, ca),
        },
    }
    ts = steamer_entry.get("timestamp")
    if ts:
        out["opening_timestamp"] = ts
    return out
