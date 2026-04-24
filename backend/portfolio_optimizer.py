from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timezone, timedelta, date


# Aligné sur frontend/src/lib/slipGenerator.ts (valueThreshold par défaut page = 0.02)
EDGE_THRESHOLD = 0.02
SLIP_MAX_KICKOFF_SPAN_MS = 48 * 60 * 60 * 1000
SAFE_MAX_LEGS = 4
SAFE_MAX_COMBO_ODD = 22.0


def _parse_match_date(match_date: str) -> Optional[date]:
    if not match_date:
        return None
    s = str(match_date).replace("Z", "+00:00")
    try:
        if "T" in s:
            dt = datetime.fromisoformat(s)
        else:
            dt = datetime.fromisoformat(s[:10])
        if dt.tzinfo is not None:
            dt = dt.astimezone(timezone.utc)
        return dt.date()
    except Exception:
        try:
            return datetime.fromisoformat(str(match_date)[:10]).date()
        except Exception:
            return None


def _match_kickoff_ms(match_date: str) -> int:
    if not match_date:
        return 0
    try:
        s = str(match_date).replace("Z", "+00:00")
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return int(dt.timestamp() * 1000)
    except Exception:
        return 0


def _is_eligible_for_portfolio(data: Dict[str, Any]) -> bool:
    """Même logique que isMatchEligibleForSlips (sans champ analyzed obligatoire ici)."""
    # Inclusion prioritaire : si le monitor a trouvé des news majeures
    is_syndicate = data.get("syndicate_status") in ["High", "Warning", "Critical"]
    if is_syndicate:
        return True

    if data.get("critical_fallback") is True \
       and not data.get("odds"): # If it's a fallback but NO odds, it's useless
        return False
    if data.get("data_status") == "CRITICAL" and not data.get("has_odds"):
        return False
        
    proba = data.get("proba") or data.get("ai_probabilities") or data.get("elo_prob")
    if not proba or not isinstance(proba, dict):
        # Fallback to ELO prob if missing (Syndicate only mode)
        return True if data.get("odds") else False
        
    h = float(proba.get("home_win") or proba.get("h", 0))
    d = float(proba.get("draw") or proba.get("d", 0))
    aw = float(proba.get("away_win") or proba.get("a", 0))
    if h <= 0 or d <= 0 or aw <= 0:
        return False if not data.get("odds") else True # Allow if we have odds to calculate edge
    s = h + d + aw
    if s < 0.85 or s > 1.15:
        return False if not data.get("odds") else True
        
    odds = data.get("odds")
    if not odds or not isinstance(odds, dict):
        return False
    try:
        # Check at least one main market exists
        has_win = float(odds.get("home_win") or 0) > 1.01
        has_over = float(odds.get("over25") or 0) > 1.01
        if not has_win and not has_over:
            return False
    except (TypeError, ValueError):
        return False
    return True


def _span_ms(times_ms: List[int]) -> int:
    valid = [t for t in times_ms if t > 0]
    if len(valid) < 2:
        return 0
    return max(valid) - min(valid)


def _pick_within_kickoff_window(
    ordered_pool: List[Dict[str, Any]], max_legs: int, max_span_ms: int
) -> List[Dict[str, Any]]:
    if not ordered_pool or max_legs <= 0:
        return []
    selected: List[Dict[str, Any]] = [ordered_pool[0]]
    used: set = {ordered_pool[0]["id"]}

    while len(selected) < max_legs:
        added = False
        for cand in ordered_pool:
            if cand["id"] in used:
                continue
            trial_times = [_match_kickoff_ms(s["match_date"]) for s in selected] + [
                _match_kickoff_ms(cand["match_date"])
            ]
            if _span_ms(trial_times) <= max_span_ms or sum(1 for t in trial_times if t > 0) < 2:
                selected.append(cand)
                used.add(cand["id"])
                added = True
                break
        if not added:
            break
    return selected


def _build_best_pick_per_match(
    fixture_id: str, data: Dict[str, Any], match_date: str
) -> Optional[Dict[str, Any]]:
    proba = data.get("proba") or data.get("ai_probabilities") or {}
    odds = data.get("odds") or {}
    h_name = data.get("home_team") or (data.get("match_info") or {}).get("home_team") or "Home"
    a_name = data.get("away_team") or (data.get("match_info") or {}).get("away_team") or "Away"
    p_home = float(proba.get("home_win") or proba.get("h", 0))
    p_draw = float(proba.get("draw") or proba.get("d", 0))
    p_away = float(proba.get("away_win") or proba.get("a", 0))
    p_dc_1x = p_home + p_draw
    p_dc_x2 = p_away + p_draw

    # Fallback to Fair Odds if Proba is missing (Raw Market Sync)
    if p_home <= 0:
        o_h = float(odds.get("home_win") or 0)
        o_d = float(odds.get("draw") or 0)
        o_a = float(odds.get("away_win") or 0)
        if o_h > 1.01 and o_d > 1.01 and o_a > 1.01:
            margin = (1/o_h + 1/o_d + 1/o_a)
            p_home = (1/o_h) / margin
            p_draw = (1/o_d) / margin
            p_away = (1/o_a) / margin
            p_dc_1x = p_home + p_draw
            p_dc_x2 = p_away + p_draw

    match_picks: List[Tuple[str, float, float]] = [
        (f"Victoire {h_name}", p_home, float(odds.get("home_win") or 0)),
        ("Match Nul", p_draw, float(odds.get("draw") or 0)),
        (f"Victoire {a_name}", p_away, float(odds.get("away_win") or 0)),
    ]
    dc1o = float(odds.get("dc_1x") or 0)
    dcx2o = float(odds.get("dc_x2") or 0)
    if dc1o > 1.01:
        match_picks.append(("Double Chance 1X", p_dc_1x, dc1o))
    if dcx2o > 1.01:
        match_picks.append(("Double Chance X2", p_dc_x2, dcx2o))

    rt = data.get("recommended_total")
    if isinstance(rt, dict) and rt.get("odd") and float(rt["odd"]) > 1.01:
        match_picks.append(
            (
                str(rt.get("label") or "Total"),
                float(rt.get("prob") or 0),
                float(rt["odd"]),
            )
        )
    else:
        o15 = float(odds.get("over15") or 0)
        if o15 > 1.01:
            p15 = float(data.get("over15") or 0) or 0.70 # Simple fallback
            match_picks.append(("Over 1.5 Buts", p15, o15))
        bt = float(odds.get("btts_yes") or 0)
        if bt > 1.01:
            pb = float(data.get("btts") or 0) or 0.50 # Simple fallback
            match_picks.append(("B.T.T.S (Oui)", pb, bt))

    o25 = float(odds.get("over25") or 0)
    if o25 > 1.01:
        match_picks.append(
            ("Over 2.5 Buts", float(data.get("over25") or 0), o25)
        )

    is_fallback = bool(data.get("is_fallback"))
    best_local = None
    best_safety = float("-inf")

    for label, pr, odd in match_picks:
        if not odd or odd <= 1.01 or pr <= 0:
            continue
        edge = pr * odd - 1.0
        if edge > EDGE_THRESHOLD or pr > 0.65:
            safety = (pr * 100.0) * 1.5 + (edge * 100.0)
            if safety > best_safety:
                best_safety = safety
                best_local = {"pick": label, "prob": pr, "odds": odd, "ev": edge}

    if not best_local:
        return None

    time_str = match_date.split("T")[1][:5] if "T" in match_date else ""
    dshort = str(match_date)[:10] if match_date else ""
    league_label = data.get("league") or (data.get("match_info") or {}).get("league") or ""
    if isinstance(league_label, str):
        league_label = league_label.strip()
    else:
        league_label = str(league_label) if league_label else ""

    return {
        "id": fixture_id,
        "home": h_name,
        "away": a_name,
        "pick": best_local["pick"],
        "prob": best_local["prob"],
        "odds": best_local["odds"],
        "ev": best_local["ev"],
        "time": time_str,
        "date_short": dshort,
        "league": league_label,
        "match_date": match_date,
        "is_fallback": is_fallback,
    }


def optimize_portfolio(
    analyzed_cache: Dict[str, Any],
    steamers_db: Optional[Dict[str, Any]] = None, # Kept for signature compatibility but ignored in favor of cache
    lookahead_days: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """
    Trois portefeuilles alignés sur slipGenerator.ts : Béton, Équilibre, Jackpot.
    Pénalisation légère same-league sur la proba jointe.
    """
    now = datetime.now(timezone.utc)
    today_d = now.date()
    end_date: Optional[date] = None
    if lookahead_days is not None:
        try:
            end_date = (now + timedelta(days=max(1, int(lookahead_days)))).date()
        except (TypeError, ValueError):
            end_date = (now + timedelta(days=7)).date()

    def date_ok(match_date: str) -> bool:
        if not match_date: return False
        md = _parse_match_date(match_date)
        if md is None: return False
        
        # Super relaxed window for Alpha integration: +/- 7 days
        # This ensures the dashboard always shows something meaningful
        min_d = (now - timedelta(days=7)).date()
        max_d = (now + timedelta(days=14)).date()
        return bool(min_d <= md <= max_d)

    all_picks: List[Dict[str, Any]] = []

    # Process cache matches
    for fixture_id, data in analyzed_cache.items():
        if not isinstance(data, dict):
            continue
        m_date = data.get("date") or (data.get("match_info") or {}).get("date") or ""
        if not m_date or not date_ok(str(m_date)):
            continue
            
        leg = _build_best_pick_per_match(str(fixture_id), data, str(m_date))
        if not leg: continue

        # Alpha metrics extraction
        metrics = data.get("alpha_metrics", {})
        z_val = 0
        if metrics:
            first_mkt = list(metrics.keys())[0]
            z_val = abs(metrics[first_mkt].get("z_score", 0))
        else:
            steamer_data = data.get("steamer", data)
            z_val = abs(float(steamer_data.get("sigma", steamer_data.get("z_score", 0))))

        # 1. Standard Eligibility
        is_standard_valid = _is_eligible_for_portfolio(data)
        
        # 2. Alpha Inclusion (Highly Inclusive)
        is_alpha_valid = (z_val >= 1.5) or (data.get("syndicate_status") in ["High", "Warning", "Critical"])
        
        if is_standard_valid or is_alpha_valid:
            if is_alpha_valid:
                leg["is_alpha"] = True
                # Artificial EV boost call for signal prioritization
                # If it's a confirmed syndicate move (High news), we boost its attractiveness
                boost = 0.05 + (z_val / 50)
                if data.get("syndicate_status") == "High":
                    boost += 0.10
                elif data.get("syndicate_status") == "Warning":
                    boost += 0.05
                    
                leg["ev"] = max(leg.get("ev", 0), boost)
            all_picks.append(leg)

    if not all_picks:
        return []

    # Sort candidates
    all_picks_by_prob = sorted(all_picks, key=lambda x: x["prob"], reverse=True)
    all_picks_by_edge = sorted(all_picks, key=lambda x: x["ev"], reverse=True)

    # --- 1. Béton (5% stake) ---
    very_safe_candidates = [
        p for p in all_picks_by_prob 
        if p["prob"] >= 0.70 or (p.get("is_alpha") and p["prob"] >= 0.60)
    ]
    very_safe_legs = _pick_within_kickoff_window(very_safe_candidates, 3, SLIP_MAX_KICKOFF_SPAN_MS * 10) # Expanded window

    # --- 2. Équilibre (2.5% stake) ---
    safe_candidates = sorted(all_picks, key=lambda x: x["prob"], reverse=True)
    safe_legs = safe_candidates[:3] # Direct pick if needed

    # --- 3. Jackpot (1% stake) ---
    value_legs = all_picks_by_edge[:6]

    portfolios: List[Dict[str, Any]] = []
    added_hashes: set = set()

    def _legs_for_response(legs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        out = []
        for leg in legs:
            x = {k: v for k, v in leg.items() if k not in ["match_date", "is_alpha"]}
            out.append(x)
        return out

    def add_portfolio(legs: List[Dict[str, Any]], stake_pct: float, fill_fb: bool, label: str = "") -> None:
        if not legs:
            return
        c_prob = 1.0
        c_odds = 1.0
        alpha_count = 0
        for leg in legs:
            c_prob *= leg["prob"]
            c_odds *= leg["odds"]
            if leg.get("is_alpha"): alpha_count += 1

        n = len(legs)
        league_keys = [(leg.get("league") or "").strip() for leg in legs]
        if any(league_keys):
            n_unique = len(set(league_keys))
            same_league_excess = max(0, n - n_unique)
        else:
            same_league_excess = 0
        ind_factor = (0.96**same_league_excess) if same_league_excess else 1.0
        c_prob_adj = c_prob * ind_factor
        c_ev = (c_prob_adj * c_odds) - 1.0

        portfolios.append(
            {
                "legs": _legs_for_response(legs),
                "combo_odds": round(c_odds, 2),
                "combo_prob": round(c_prob_adj * 100, 1),
                "combo_ev": round(c_ev * 100, 2),
                "suggested_stake": stake_pct,
                "kelly_raw": 0.0,
                "edge_fill_fallback": fill_fb,
                "same_league_excess": same_league_excess,
                "same_league_factor": round(ind_factor, 4) if same_league_excess else None,
                "is_alpha": alpha_count > 0,
                "type": label if label else ("ALPHA SYNDICATE" if alpha_count > 0 else "OPTIMIZED")
            }
        )

    def try_add(legs: List[Dict[str, Any]], stake_pct: float, fill_fb: bool, label: str = "") -> None:
        if not legs:
            return
        leg_ids = tuple(sorted(str(l["id"]) for l in legs))
        if leg_ids not in added_hashes:
            added_hashes.add(leg_ids)
            add_portfolio(legs, stake_pct, fill_fb, label)

    try_add(very_safe_legs, 5.0, False, "Béton")
    try_add(safe_legs, 2.5, False, "Équilibre")
    try_add(value_legs, 1.0, False, "Jackpot")

    return portfolios
