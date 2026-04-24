from market_line_value import build_opening_vs_current_1x2


def test_line_value_none_without_steamer():
    assert build_opening_vs_current_1x2(None, {"home_win": 2.0}) is None


def test_line_value_pct_when_odds_shorten():
    steamer = {"open_home": 2.0, "open_draw": 3.5, "open_away": 4.0, "timestamp": "t"}
    current = {"home_win": 1.8, "draw": 3.5, "away_win": 4.2}
    out = build_opening_vs_current_1x2(steamer, current)
    assert out is not None
    assert out["pct_vs_open"]["home_win"] is not None
    # 2.0/1.8 - 1 ≈ 11.11%
    assert out["pct_vs_open"]["home_win"] > 10
