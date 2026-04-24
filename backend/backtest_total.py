#!/usr/bin/env python3
from __future__ import annotations

import os
import pickle
import sys
from datetime import datetime
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
from scipy.stats import poisson as poisson_pmf

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

DATASET_PATH = os.path.join(BASE_DIR, "ml_dataset.csv")
MODEL_PATH = os.path.join(BASE_DIR, "xgboost_model.pkl")
XGB_V4_PATH = os.path.join(BASE_DIR, "xgb_model_v4.pkl")
REPORT_PATH = os.path.join(BASE_DIR, "backtest_total_report.md")

INITIAL_BANKROLL = 1000.0
STAKE = 20.0
MIN_EDGE_PCT = 5.0
MIN_ODD_ALLOWED = float(os.environ.get("BACKTEST_MIN_ODD_ALLOWED", "1.2"))
MAX_ODD_ALLOWED = float(os.environ.get("BACKTEST_MAX_ODD_ALLOWED", "8.0"))
MIN_ODD_GOALS = float(os.environ.get("BACKTEST_MIN_ODD_GOALS", "1.35"))
MAX_ODD_GOALS = float(os.environ.get("BACKTEST_MAX_ODD_GOALS", "4.5"))
MIN_EDGE_1X2_PCT = float(os.environ.get("BACKTEST_MIN_EDGE_1X2_PCT", "6.5"))
MIN_EDGE_GOALS_PCT = float(os.environ.get("BACKTEST_MIN_EDGE_GOALS_PCT", "5.0"))
MAX_1X2_ENTROPY = float(os.environ.get("BACKTEST_MAX_1X2_ENTROPY", "1.08"))
TEST_FRACTION = 0.05 if os.environ.get("BACKTEST_TOTAL_QUICK") else 0.2
LEAGUE_MIN_TRAIN_BETS = int(os.environ.get("BACKTEST_LEAGUE_MIN_TRAIN_BETS", "80"))
LEAGUE_ROI_BLOCK_THRESHOLD_PCT = float(os.environ.get("BACKTEST_LEAGUE_ROI_BLOCK_THRESHOLD_PCT", "-1.0"))
FALLBACK_BLOCK_COUNT = int(os.environ.get("BACKTEST_FALLBACK_BLOCK_COUNT", "2"))
FALLBACK_MIN_TRAIN_BETS = int(os.environ.get("BACKTEST_FALLBACK_MIN_TRAIN_BETS", "20"))
FALLBACK_MAX_ROI_PCT = float(os.environ.get("BACKTEST_FALLBACK_MAX_ROI_PCT", "2.0"))
FALLBACK_FORCE_WORST = int(os.environ.get("BACKTEST_FALLBACK_FORCE_WORST", "1"))
HARD_BLOCK_LEAGUES_RAW = os.environ.get("BACKTEST_HARD_BLOCK_LEAGUES", "")
SWEEP_HARD_BLOCKS = os.environ.get("BACKTEST_SWEEP_HARD_BLOCKS", "")


def _parse_league_ids_csv(raw: str) -> set[int]:
    out: set[int] = set()
    for part in (raw or "").split(","):
        p = part.strip()
        if not p:
            continue
        try:
            out.add(int(p))
        except Exception:
            continue
    return out


def _normalize_ids_csv(raw: str) -> str:
    ids = sorted(list(_parse_league_ids_csv(raw)))
    return ",".join(str(x) for x in ids)


def _parse_sweep_combos(raw: str) -> List[str]:
    combos: List[str] = []
    for part in (raw or "").split(";"):
        norm = _normalize_ids_csv(part.strip())
        if norm not in combos:
            combos.append(norm)
    return combos

LEAGUE_NAMES = {39: "England — Premier League", 61: "France — Ligue 1", 78: "Germany — Bundesliga", 135: "Italy — Serie A", 140: "Spain — La Liga", 2: "UEFA Champions League", 3: "UEFA Europa League", 848: "UEFA Conference League", 62: "France — Ligue 2"}

from ai_tools.ensemble_engine import EnsembleEngine  # noqa: E402
from ai_tools import monte_carlo  # noqa: E402
from ai_tools.probability_calibrator import SegmentedOVR1x2Calibrator  # noqa: E402
from elo_engine import EloEngine  # noqa: E402
from ai_tools.nn_engine import NNEngine  # noqa: E402
from main import get_poisson_probs, get_best_side_recommendation  # noqa: E402


def _poisson_goal_markets(lh: float, la: float, max_g: int = 12) -> Dict[str, float]:
    o25 = btts = 0.0
    for gh in range(max_g + 1):
        for ga in range(max_g + 1):
            pr = poisson_pmf.pmf(gh, lh) * poisson_pmf.pmf(ga, la)
            if gh + ga > 2:
                o25 += pr
            if gh >= 1 and ga >= 1:
                btts += pr
    return {"over_2_5": float(min(1.0, o25)), "under_2_5": float(max(0.0, 1.0 - o25)), "btts": float(min(1.0, btts))}


def _outcome_from_label(label: str) -> str | None:
    s = (label or "").strip().lower()
    if "domicile" in s:
        return "home"
    if "nul" in s:
        return "draw"
    if "ext" in s:
        return "away"
    return None


def _goals_odds_for_row(row: pd.Series, gm: Dict[str, float]) -> Dict[str, float]:
    out = {
        "over25": float(row.get("odds_over25", 0) or 0),
        "under25": float(row.get("odds_under25", 0) or 0),
        "btts_yes": float(row.get("odds_btts_yes", 0) or 0),
    }
    if out["over25"] <= 1.01:
        out["over25"] = max(1.05, 0.97 / max(0.02, gm["over_2_5"]))
    if out["under25"] <= 1.01:
        out["under25"] = max(1.05, 0.97 / max(0.02, gm["under_2_5"]))
    if out["btts_yes"] <= 1.01:
        out["btts_yes"] = max(1.05, 0.97 / max(0.02, gm["btts"]))
    return out


def _ensemble_1x2_for_row(row: pd.Series, elo_engine: EloEngine, xgb_model, xgb_bundle) -> Tuple[float, float, float]:
    hx, ax = float(row.get("home_xg", 1.2) or 1.2), float(row.get("away_xg", 1.0) or 1.0)
    elo_diff = float(row.get("elo_diff", 0) or 0)
    league_id = int(row.get("league_id", 0) or 0)
    p_h_pois, p_d_pois, p_a_pois = get_poisson_probs(max(0.1, hx), max(0.1, ax))
    p_h_dc, p_d_dc, p_a_dc = EnsembleEngine.get_dixon_coles_probs(max(0.1, hx), max(0.1, ax), rho=float(monte_carlo.LEAGUE_RHOS.get(league_id, 0.18)))
    p_h_elo, p_d_elo, p_a_elo = elo_engine.get_probabilities(1500 + elo_diff / 2, 1500 - elo_diff / 2)
    p_h_xgb, p_d_xgb, p_a_xgb = 0.33, 0.33, 0.34
    if xgb_model and xgb_bundle:
        try:
            feats = xgb_bundle.get("features", [])
            vec = []
            for f in feats:
                if f == "home_form":
                    vec.append(float(row.get("home_form", 50)))
                elif f == "away_form":
                    vec.append(float(row.get("away_form", 50)))
                elif f == "home_avg_gf":
                    vec.append(float(row.get("home_avg_gf", 1.4)))
                elif f == "away_avg_gf":
                    vec.append(float(row.get("away_avg_gf", 1.2)))
                elif f == "home_avg_ga":
                    vec.append(float(row.get("home_avg_ga", 1.2)))
                elif f == "away_avg_ga":
                    vec.append(float(row.get("away_avg_ga", 1.2)))
                elif f == "home_xg":
                    vec.append(hx)
                elif f == "away_xg":
                    vec.append(ax)
                elif f == "xg_diff":
                    vec.append(hx - ax)
                elif f == "home_shots_target":
                    vec.append(float(row.get("home_shots_target", 4)))
                elif f == "away_shots_target":
                    vec.append(float(row.get("away_shots_target", 3)))
                elif f == "elo_diff":
                    vec.append(elo_diff)
                else:
                    vec.append(0.0)
            proba = xgb_model.predict_proba(np.array([vec], dtype=np.float32))[0]
            p_h_xgb, p_d_xgb, p_a_xgb = float(proba[2]), float(proba[1]), float(proba[0])
        except Exception:
            pass
    p_h, p_d, p_a = (p_h_pois + p_h_dc + p_h_elo + p_h_xgb) / 4, (p_d_pois + p_d_dc + p_d_elo + p_d_xgb) / 4, (p_a_pois + p_a_dc + p_a_elo + p_a_xgb) / 4
    s = max(1e-9, p_h + p_d + p_a)
    return p_h / s, p_d / s, p_a / s


def run_backtest(hard_block_leagues_raw: str | None = None) -> Dict[str, Any]:
    if not os.path.exists(DATASET_PATH):
        return {"error": f"Dataset introuvable: {DATASET_PATH}"}
    df = pd.read_csv(DATASET_PATH)
    for c in ["odds_home", "odds_draw", "odds_away", "home_xg", "away_xg", "elo_diff"]:
        if c not in df.columns:
            df[c] = 0.0
    n_test = max(50, int(len(df) * TEST_FRACTION))
    n_test = min(n_test, len(df))
    train_df = df.iloc[:-n_test].copy() if len(df) > n_test else df.iloc[:0].copy()
    test_df = df.iloc[-n_test:].copy()

    elo_engine = EloEngine()
    _ = NNEngine()
    xgb_model = None
    xgb_bundle = None
    for p in (MODEL_PATH, XGB_V4_PATH):
        if os.path.exists(p):
            try:
                with open(p, "rb") as f:
                    xgb_bundle = pickle.load(f)
                xgb_model = xgb_bundle.get("model") if isinstance(xgb_bundle, dict) else xgb_bundle
                break
            except Exception:
                pass

    min_edge_1x2 = MIN_EDGE_1X2_PCT / 100.0
    min_edge_goals = MIN_EDGE_GOALS_PCT / 100.0

    def odd_ok(o: float) -> bool:
        return MIN_ODD_ALLOWED <= o <= MAX_ODD_ALLOWED

    def odd_goals_ok(o: float) -> bool:
        return MIN_ODD_GOALS <= o <= MAX_ODD_GOALS

    def ent(p1: float, px: float, p2: float) -> float:
        vals = [max(1e-12, p1), max(1e-12, px), max(1e-12, p2)]
        return float(-(vals[0] * np.log(vals[0]) + vals[1] * np.log(vals[1]) + vals[2] * np.log(vals[2])))

    cal = SegmentedOVR1x2Calibrator(n_bins=20, min_count_per_bin=25, min_segment_samples=250)
    if len(train_df) > 200:
        probs_t, outs_t, segs_t = [], [], []
        for _, r in train_df.iterrows():
            ph, pd_, pa = _ensemble_1x2_for_row(r, elo_engine, xgb_model, xgb_bundle)
            hg, ag = int(r.get("home_goals", 0) or 0), int(r.get("away_goals", 0) or 0)
            out = "home" if hg > ag else ("away" if ag > hg else "draw")
            probs_t.append([ph, pd_, pa]); outs_t.append(out); segs_t.append(str(int(r.get("league_id", 0))))
        cal.fit(probs_t, outs_t, segs_t)

    train_league = {}
    for _, r in train_df.iterrows():
        lid = int(r.get("league_id", 0))
        ph, pd_, pa = _ensemble_1x2_for_row(r, elo_engine, xgb_model, xgb_bundle)
        if cal.fitted:
            pr = cal.predict_one(ph, pd_, pa, segment=str(lid)); ph, pd_, pa = pr["home"], pr["draw"], pr["away"]
        rec = get_best_side_recommendation(ph, pd_, pa, {"home_win": float(r.get("odds_home", 2.0) or 2.0), "draw": float(r.get("odds_draw", 3.2) or 3.2), "away_win": float(r.get("odds_away", 3.5) or 3.5)})
        out = _outcome_from_label(rec.get("label") or "")
        if not out or float(rec.get("edge", 0)) < min_edge_1x2 or ent(ph, pd_, pa) > MAX_1X2_ENTROPY:
            continue
        odd = float(r.get("odds_home", 2.0) if out == "home" else (r.get("odds_draw", 3.2) if out == "draw" else r.get("odds_away", 3.5)))
        if not odd_ok(odd):
            continue
        hg, ag = int(r.get("home_goals", 0) or 0), int(r.get("away_goals", 0) or 0)
        actual = "home" if hg > ag else ("away" if ag > hg else "draw")
        net = STAKE * (odd - 1) if actual == out else -STAKE
        st = train_league.setdefault(lid, {"bets": 0, "profit": 0.0}); st["bets"] += 1; st["profit"] += net
    blocked = set()
    for lid, st in train_league.items():
        b = st["bets"]; roi = (st["profit"] / (b * STAKE) * 100.0) if b else 0.0
        if b >= LEAGUE_MIN_TRAIN_BETS and roi <= LEAGUE_ROI_BLOCK_THRESHOLD_PCT:
            blocked.add(lid)
    fallback_blocked = set()
    # Fallback anti-drift: if strict gating blocks nothing, remove worst train leagues.
    if not blocked and FALLBACK_BLOCK_COUNT > 0:
        eligible = []
        for lid, st in train_league.items():
            b = st["bets"]
            roi = (st["profit"] / (b * STAKE) * 100.0) if b else 0.0
            if b >= FALLBACK_MIN_TRAIN_BETS and roi <= FALLBACK_MAX_ROI_PCT:
                eligible.append((roi, lid))
        # Force mode: if no league passes ROI threshold, still block worst train leagues.
        if not eligible and FALLBACK_FORCE_WORST:
            for lid, st in train_league.items():
                b = st["bets"]
                roi = (st["profit"] / (b * STAKE) * 100.0) if b else 0.0
                if b >= max(5, FALLBACK_MIN_TRAIN_BETS // 2):
                    eligible.append((roi, lid))
        eligible.sort(key=lambda x: x[0])
        for _, lid in eligible[:FALLBACK_BLOCK_COUNT]:
            blocked.add(lid)
            fallback_blocked.add(lid)
    hard_block_raw = HARD_BLOCK_LEAGUES_RAW if hard_block_leagues_raw is None else (hard_block_leagues_raw or "")
    hard_blocked = _parse_league_ids_csv(hard_block_raw)
    blocked.update(hard_blocked)

    markets = {"1X2": {"bets": 0, "wins": 0, "profit": 0.0, "label": "1X2 (Domicile/Nul/Extérieur)"}, "Over 2.5": {"bets": 0, "wins": 0, "profit": 0.0, "label": "Over 2.5 buts"}, "Under 2.5": {"bets": 0, "wins": 0, "profit": 0.0, "label": "Under 2.5 buts"}, "BTTS Oui": {"bets": 0, "wins": 0, "profit": 0.0, "label": "BTTS (Both Teams To Score)"}}
    alertes = []
    by_league = {}

    for _, r in test_df.iterrows():
        lid = int(r.get("league_id", 0))
        hg, ag = int(r.get("home_goals", 0) or 0), int(r.get("away_goals", 0) or 0)
        actual = "home" if hg > ag else ("away" if ag > hg else "draw")
        ph, pd_, pa = _ensemble_1x2_for_row(r, elo_engine, xgb_model, xgb_bundle)
        if cal.fitted:
            pr = cal.predict_one(ph, pd_, pa, segment=str(lid)); ph, pd_, pa = pr["home"], pr["draw"], pr["away"]
        rec = get_best_side_recommendation(ph, pd_, pa, {"home_win": float(r.get("odds_home", 2.0) or 2.0), "draw": float(r.get("odds_draw", 3.2) or 3.2), "away_win": float(r.get("odds_away", 3.5) or 3.5)})
        out = _outcome_from_label(rec.get("label") or "")
        if out and lid not in blocked and float(rec.get("edge", 0)) >= min_edge_1x2 and ent(ph, pd_, pa) <= MAX_1X2_ENTROPY:
            odd = float(r.get("odds_home", 2.0) if out == "home" else (r.get("odds_draw", 3.2) if out == "draw" else r.get("odds_away", 3.5)))
            if odd_ok(odd):
                win = actual == out
                net = STAKE * (odd - 1) if win else -STAKE
                markets["1X2"]["bets"] += 1; markets["1X2"]["wins"] += 1 if win else 0; markets["1X2"]["profit"] += net
                st = by_league.setdefault(lid, {"bets": 0, "wins": 0, "profit": 0.0}); st["bets"] += 1; st["wins"] += 1 if win else 0; st["profit"] += net
                alertes.append({"type": "Value 1X2", "match": f"{r.get('home_team', '?')} vs {r.get('away_team', '?')}", "league": LEAGUE_NAMES.get(lid, f"Ligue #{lid}"), "pick": rec.get("label", ""), "odd": round(odd, 2), "edge_pct": round(float(rec.get('edge', 0))*100, 2), "score": f"{hg}-{ag}", "result": "✅" if win else "❌", "profit": round(net, 2)})

        gm = _poisson_goal_markets(max(0.1, float(r.get("home_xg", 1.0))), max(0.1, float(r.get("away_xg", 1.0))))
        go = _goals_odds_for_row(r, gm)
        total = hg + ag
        for mkey, prob, odd, ok in [
            ("Over 2.5", gm["over_2_5"], float(go["over25"]), total > 2),
            ("Under 2.5", gm["under_2_5"], float(go["under25"]), total <= 2),
            ("BTTS Oui", gm["btts"], float(go["btts_yes"]), hg >= 1 and ag >= 1),
        ]:
            if not odd_goals_ok(odd):
                continue
            edge = prob * odd - 1
            if edge < min_edge_goals:
                continue
            net = STAKE * (odd - 1) if ok else -STAKE
            markets[mkey]["bets"] += 1; markets[mkey]["wins"] += 1 if ok else 0; markets[mkey]["profit"] += net
            st = by_league.setdefault(lid, {"bets": 0, "wins": 0, "profit": 0.0}); st["bets"] += 1; st["wins"] += 1 if ok else 0; st["profit"] += net
            alertes.append({"type": f"Value {mkey}", "match": f"{r.get('home_team', '?')} vs {r.get('away_team', '?')}", "league": LEAGUE_NAMES.get(lid, f"Ligue #{lid}"), "pick": mkey, "odd": round(odd, 2), "edge_pct": round(edge*100, 2), "score": f"{hg}-{ag}", "result": "✅" if ok else "❌", "profit": round(net, 2)})

    ranked = []
    for k, d in markets.items():
        n = d["bets"]; wr = (d["wins"] / n * 100.0) if n else 0.0; roi = (d["profit"] / (n * STAKE) * 100.0) if n else 0.0
        ranked.append({"market": k, "label": d["label"], "bets": n, "wins": d["wins"], "win_rate": wr, "profit": d["profit"], "roi": roi})
    ranked.sort(key=lambda x: (x["roi"], x["bets"]), reverse=True)
    by_l = []
    for lid, st in sorted(by_league.items(), key=lambda x: x[1]["profit"], reverse=True):
        n = st["bets"]; by_l.append({"league_id": lid, "name": LEAGUE_NAMES.get(lid, f"Ligue #{lid}"), "bets": n, "wins": st["wins"], "win_rate": (st["wins"]/n*100.0) if n else 0.0, "profit": st["profit"], "roi": (st["profit"]/(n*STAKE)*100.0) if n else 0.0})

    return {
        "matches_tested": len(test_df),
        "stake": STAKE,
        "min_edge_pct": MIN_EDGE_PCT,
        "odd_range_filter": {"min": MIN_ODD_ALLOWED, "max": MAX_ODD_ALLOWED},
        "strategy_filters": {"min_edge_1x2_pct": MIN_EDGE_1X2_PCT, "min_edge_goals_pct": MIN_EDGE_GOALS_PCT, "max_1x2_entropy": MAX_1X2_ENTROPY, "goals_odd_range": {"min": MIN_ODD_GOALS, "max": MAX_ODD_GOALS}, "league_min_train_bets": LEAGUE_MIN_TRAIN_BETS, "league_roi_block_threshold_pct": LEAGUE_ROI_BLOCK_THRESHOLD_PCT, "fallback_block_count": FALLBACK_BLOCK_COUNT, "fallback_min_train_bets": FALLBACK_MIN_TRAIN_BETS, "fallback_max_roi_pct": FALLBACK_MAX_ROI_PCT, "fallback_force_worst": FALLBACK_FORCE_WORST, "hard_block_leagues_raw": hard_block_raw},
        "league_policy": {"blocked_1x2_leagues": sorted(list(blocked)), "fallback_blocked_1x2_leagues": sorted(list(fallback_blocked)), "hard_blocked_1x2_leagues": sorted(list(hard_blocked))},
        "calibration": {"enabled": bool(cal.fitted), "method": "ovr_binning_v2_segmented_by_league", "active_segment_calibrators": len(cal.segment_cals)},
        "markets": ranked,
        "best_market": ranked[0]["market"] if ranked else None,
        "best_roi": ranked[0]["roi"] if ranked else 0.0,
        "alertes": alertes,
        "by_league": by_l,
        "total_alertes": len(alertes),
    }


def run_sweep() -> List[Dict[str, Any]]:
    combos = _parse_sweep_combos(SWEEP_HARD_BLOCKS)
    if not combos:
        return []
    rows: List[Dict[str, Any]] = []
    for combo in combos:
        res = run_backtest(hard_block_leagues_raw=combo)
        m1x2 = next((m for m in res.get("markets", []) if m.get("market") == "1X2"), {"bets": 0, "roi": 0.0, "profit": 0.0, "win_rate": 0.0})
        rows.append({
            "combo": combo or "(none)",
            "blocked_count": len((res.get("league_policy") or {}).get("blocked_1x2_leagues", [])),
            "bets_1x2": int(m1x2.get("bets", 0)),
            "roi_1x2": float(m1x2.get("roi", 0.0)),
            "profit_1x2": float(m1x2.get("profit", 0.0)),
            "win_rate_1x2": float(m1x2.get("win_rate", 0.0)),
        })
    rows.sort(key=lambda r: (r["roi_1x2"], r["profit_1x2"], r["bets_1x2"]), reverse=True)
    return rows


def write_report(result: Dict[str, Any]) -> str:
    lines = [
        "# 📊 BACKTEST TOTAL — Rapport détaillé",
        "",
        f"**Généré le** : {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"**Matchs testés** : {result.get('matches_tested', 0)}",
        f"**Mise** : {result.get('stake', 20)} € | **Edge min** : {result.get('min_edge_pct', 5)}%",
        f"**Filtre cotes** : [{(result.get('odd_range_filter') or {}).get('min', 1.2)} ; {(result.get('odd_range_filter') or {}).get('max', 8.0)}]",
        f"**Filtres stratégie** : 1X2 edge>={(result.get('strategy_filters') or {}).get('min_edge_1x2_pct', 6.5)}% ; goals edge>={(result.get('strategy_filters') or {}).get('min_edge_goals_pct', 5.0)}% ; entropy1X2<={(result.get('strategy_filters') or {}).get('max_1x2_entropy', 1.08)}",
        f"**League gating** : {len((result.get('league_policy') or {}).get('blocked_1x2_leagues', []))} ligue(s) bloquée(s) (seuil ROI train <= {(result.get('strategy_filters') or {}).get('league_roi_block_threshold_pct', -1.0)}% avec >= {(result.get('strategy_filters') or {}).get('league_min_train_bets', 80)} paris)",
        f"**Fallback gating** : {len((result.get('league_policy') or {}).get('fallback_blocked_1x2_leagues', []))} ligue(s) bloquée(s) (top {(result.get('strategy_filters') or {}).get('fallback_block_count', 2)} ligues faibles, ROI <= {(result.get('strategy_filters') or {}).get('fallback_max_roi_pct', 2.0)}%, >= {(result.get('strategy_filters') or {}).get('fallback_min_train_bets', 20)} paris, force_worst={(result.get('strategy_filters') or {}).get('fallback_force_worst', 1)})",
        f"**Hard gating** : {len((result.get('league_policy') or {}).get('hard_blocked_1x2_leagues', []))} ligue(s) bloquée(s) (ids='{(result.get('strategy_filters') or {}).get('hard_block_leagues_raw', '')}')",
        f"**Calibration 1X2** : {('active' if (result.get('calibration') or {}).get('enabled') else 'inactive')} ({(result.get('calibration') or {}).get('method', 'n/a')})",
        "",
        "---",
        "",
        "## 1. Classement par marché (ROI)",
        "",
        "| Marché | Paris | Win Rate | P&L | ROI |",
        "|--------|-------|----------|-----|-----|",
    ]
    for m in result.get("markets", []):
        lines.append(f"| {'🟢' if m['roi'] > 0 else '🔴'} {m['label']} | {m['bets']} | {m['win_rate']:.1f}% | {m['profit']:+.0f} € | {m['roi']:+.2f}% |")
    lines.extend(["", "---", "", "## 2. Performance par ligue", "", "| Ligue | Paris | Win Rate | P&L | ROI |", "|-------|-------|----------|-----|-----|"])
    for lg in result.get("by_league", [])[:15]:
        lines.append(f"| {'🟢' if lg['roi'] > 0 else '🔴'} {lg['name']} | {lg['bets']} | {lg['win_rate']:.1f}% | {lg['profit']:+.0f} € | {lg['roi']:+.2f}% |")
    sweep_rows = result.get("sweep") or []
    if sweep_rows:
        lines.extend([
            "",
            "---",
            "",
            "## 3. Sweep hard-gating (ROI 1X2)",
            "",
            "| Combo ligues bloquées | Nb ligues bloquées | Paris 1X2 | WR 1X2 | P&L 1X2 | ROI 1X2 |",
            "|------------------------|-------------------|-----------|--------|----------|----------|",
        ])
        for row in sweep_rows[:10]:
            lines.append(
                f"| {row.get('combo','')} | {row.get('blocked_count',0)} | {row.get('bets_1x2',0)} | "
                f"{row.get('win_rate_1x2',0.0):.1f}% | {row.get('profit_1x2',0.0):+.0f} € | {row.get('roi_1x2',0.0):+.2f}% |"
            )

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return REPORT_PATH


def main() -> None:
    print("=" * 60)
    print("BACKTEST TOTAL — Ce qu'on prédit le mieux")
    print("=" * 60)
    print(f"Données: {DATASET_PATH}")
    print(f"Mise: {STAKE} € | Edge min: {MIN_EDGE_PCT}% | Test: {TEST_FRACTION:.0%} derniers matchs\n")
    result = run_backtest()
    if "error" in result:
        print(f"ERREUR: {result['error']}")
        return
    sweep_rows = run_sweep()
    if sweep_rows:
        result["sweep"] = sweep_rows
    for i, m in enumerate(result["markets"], 1):
        icon = "🥇" if i == 1 else ("🥈" if i == 2 else ("🥉" if i == 3 else "  "))
        if m["bets"] == 0:
            print(f"{icon} {m['label']}: 0 paris")
        else:
            print(f"{icon} {m['label']}: {m['bets']} paris | WR {m['win_rate']:.1f}% | P&L {m['profit']:+.0f} € | ROI {m['roi']:+.2f}%")
    print("\n" + "—" * 60)
    if result.get("best_market"):
        print(f"✅ CE QUE TU PRÉDITS LE MIEUX : {result['best_market']} (ROI {result.get('best_roi', 0):+.2f}%)")
    p = write_report(result)
    print(f"\n📄 Rapport détaillé : {p}")
    print(f"   ({result.get('total_alertes', 0)} alertes simulées, détail par ligue)")
    if sweep_rows:
        print("\n🧪 Sweep hard-gating (top 3):")
        for i, row in enumerate(sweep_rows[:3], 1):
            print(
                f" {i}. [{row['combo']}] -> ROI 1X2 {row['roi_1x2']:+.2f}% | "
                f"P&L {row['profit_1x2']:+.0f} € | Paris {row['bets_1x2']}"
            )
    print("=" * 60)


if __name__ == "__main__":
    main()
