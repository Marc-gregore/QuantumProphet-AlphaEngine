"""Tests unitaires : pente historique et garde « ne pas chasser »."""
from ai_tools.market_timing import (
    chase_price_flags,
    enrich_steamer_dict,
    extrapolate_odd_next_step,
    linear_slope_decimal_per_hour,
    parse_history_series,
)


def test_parse_and_slope_three_points():
    history = [
        {"time": "2026-01-01T12:00:00+00:00", "odds": {"h": 2.10, "d": 3.2, "a": 3.5}},
        {"time": "2026-01-01T12:30:00+00:00", "odds": {"h": 2.02, "d": 3.2, "a": 3.5}},
        {"time": "2026-01-01T13:00:00+00:00", "odds": {"h": 1.95, "d": 3.2, "a": 3.5}},
    ]
    pts = parse_history_series(history, "h")
    assert len(pts) == 3
    slope = linear_slope_decimal_per_hour(pts)
    assert slope is not None
    assert slope < 0
    pred = extrapolate_odd_next_step(pts, 0.5)
    assert pred is not None
    assert pred < 1.95


def test_enrich_steamer_dict():
    sd = {"drop_home": 0.0}
    history = [
        {"time": "2026-01-01T12:00:00+00:00", "odds": {"h": 2.0, "d": 3.0, "a": 4.0}},
        {"time": "2026-01-01T13:00:00+00:00", "odds": {"h": 1.9, "d": 3.0, "a": 4.0}},
    ]
    enrich_steamer_dict(sd, history, 1.9, 3.0, 4.0)
    assert sd.get("velocity_home_per_hr") is not None
    assert sd.get("extrapolated_odd_30m_home") is not None


def test_chase_price_flags_syndicate_ate_value():
    # Cote effondrée vs open ; fair modèle au-dessus de la cote actuelle → ne pas chasser
    p_home = 0.55
    fair = 1 / p_home
    out = chase_price_flags(
        p_home,
        0.25,
        0.20,
        1.90,
        3.5,
        4.5,
        1.62,
        3.5,
        4.5,
        move_threshold=0.10,
    )
    assert out["do_not_chase_home"] is True
    assert fair > 1.62
    assert any("effondrement" in n for n in out["notes"])


def test_chase_price_no_flag_small_move():
    out = chase_price_flags(
        0.5,
        0.25,
        0.25,
        2.0,
        3.5,
        3.5,
        1.95,
        3.5,
        3.5,
        move_threshold=0.10,
    )
    assert out["do_not_chase_home"] is False
