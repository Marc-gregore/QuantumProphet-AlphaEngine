
import os
import json
from typing import Dict, List, Any, Optional
from datetime import datetime

# Syndicate Context (Injuries/Team News)
from syndicate_context import syndicate_context

# Robust imports
try:
    import pandas as pd
except ImportError:
    pd = None

from core.live_odds_client import live_odds_client

try:
    import numpy as np
except ImportError:
    np = None

import math
from elo_engine import elo_engine
from ai_tools.monte_carlo import run_monte_carlo_simulation

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STRATEGY_CONFIG = os.path.join(BASE_DIR, "strategy_calibration.json")


def _parse_engine_side_1x2(match_data: Dict[str, Any]) -> Optional[str]:
    """HOME | DRAW | AWAY depuis recommended_side, sinon argmax proba 1X2."""
    proba = match_data.get("proba") or {}
    rec = match_data.get("recommended_side") or match_data.get("bankroll_management", {}).get("recommended_side") or {}
    label = str(rec.get("label", ""))
    if label and "Pas de" not in label:
        if "Domicile" in label or "domicile" in label:
            return "HOME"
        if "Ext" in label or "extérieur" in label.lower() or "exterieur" in label.lower():
            return "AWAY"
        if "Nul" in label or "nul" in label:
            return "DRAW"
    ph = float(proba.get("home_win") or 0)
    pd_ = float(proba.get("draw") or 0)
    pa = float(proba.get("away_win") or 0)
    m = max(ph, pd_, pa)
    if m <= 0:
        return None
    if m == ph:
        return "HOME"
    if m == pd_:
        return "DRAW"
    return "AWAY"


def _proba_edge_for_side(match_data: Dict[str, Any], side: str) -> tuple:
    proba = match_data.get("proba") or {}
    odds = match_data.get("odds") or {}
    if side == "HOME":
        p, o = float(proba.get("home_win", 0)), float(odds.get("home_win", 0))
    elif side == "DRAW":
        p, o = float(proba.get("draw", 0)), float(odds.get("draw", 0))
    else:
        p, o = float(proba.get("away_win", 0)), float(odds.get("away_win", 0))
    edge = (p * o) - 1.0 if p > 0 and o > 1.0 else 0.0
    return p, edge


def _pick_is_outcome_family(pick_type: str) -> bool:
    """True si le pick porte sur un résultat (1X2 / DC / DNB), pas sur buts."""
    s = str(pick_type)
    if "Over" in s or "Under" in s or "BTTS" in s:
        return False
    return True


def _market_action_code(market_signal: str) -> str:
    if market_signal == "Sharp (Aligned)":
        return "ALIGNED"
    if market_signal == "Against (Contradiction)":
        return "CONTRADICTION"
    if market_signal == "Sharp Move (Unrelated)":
        return "SHARP_UNRELATED"
    return "NEUTRAL"


class StrategyEngine:
    """
    Engine to calibrate betting recommendations based on historical ROI and Risk (Chaos).
    """
    def __init__(self):
        self.league_weights: Dict[str, Any] = {}
        self.load_calibration()

    def load_calibration(self):
        """Load historical league performance to apply as weights."""
        if os.path.exists(STRATEGY_CONFIG):
            try:
                with open(STRATEGY_CONFIG, 'r') as f:
                    self.league_weights = json.load(f)
            except:
                self.league_weights = {}
        
        if not self.league_weights:
            # Defaults based on general market liquidity and model stability
            self.league_weights = {
                "Premier League": {"weight": 1.15, "volatility": "low"},
                "Ligue 1": {"weight": 1.05, "volatility": "medium"},
                "La Liga": {"weight": 1.10, "volatility": "low"},
                "Serie A": {"weight": 1.08, "volatility": "medium"},
                "Bundesliga": {"weight": 1.12, "volatility": "medium"},
                "Champions League": {"weight": 1.20, "volatility": "low"}
            }

    def get_league_config(self, league_name: str) -> Dict[str, Any]:
        """Fuzzy match league name to get its configuration."""
        config = self.league_weights.get(league_name)
        if not config:
            # Try to find a partial match
            for name, cfg in self.league_weights.items():
                if name.lower() in league_name.lower() or league_name.lower() in name.lower():
                    config = cfg
                    break
        return config or {"weight": 1.0, "volatility": "high", "min_edge": 0.05}

    def get_strategy_score(self, league_name: str, edge: float, chaos_index: float) -> Dict[str, Any]:
        """
        Calculate a final 'Strategy Score' (0-100) combining Edget, League Weight, and Chaos.
        Better scores indicate higher structural reliability.
        """
        config = self.get_league_config(league_name)
        weight = float(config.get("weight", 1.0))
        
        # Chaos Penalty: High chaos (variance) reduces the perceived edge
        # Baseline chaos is around 1.0. Above 1.2 is dangerous.
        chaos_multiplier = 1.0 / max(1.0, float(chaos_index))
        
        # Final Strategy Alpha
        alpha_score = (float(edge) * 100.0) * weight * chaos_multiplier
        
        # Normalize to 0-100 'Confidence Level'
        # Simple scaling: 10% edge with 1.0 weight = 50 confidence
        confidence = max(0.0, min(100.0, alpha_score * 5.0))
        
        return {
            "alpha_score": round(float(alpha_score), 2),
            "confidence": round(float(confidence), 1),
            "volatility": config.get("volatility", "high"),
            "league_weight": weight,
            "chaos_impact": round(float((1.0 - chaos_multiplier) * 100.0), 1)
        }

    def update_from_backtest(self, report_data: List[Dict[str, Any]]):
        """Update weights based on real backtest results."""
        for entry in report_data:
            league = entry.get("name")
            if not league: continue
            
            roi = float(entry.get("roi", 0.0))
            
            # Dynamic Weighting & Thresholding
            # High ROI leagues get a boost, negative ROI get a penalty and higher min_edge
            weight = 1.0 + (roi / 100.0)
            min_edge = 0.05
            
            if roi < 0:
                min_edge = 0.10
                weight = 0.5
            elif roi < 5:
                # Poor performance threshold (Increase quality requirements)
                min_edge = 0.07 
                weight = 0.8
            elif roi > 15:
                # Elite performance boost
                weight = 1.2
            
            win_rate = float(entry.get("win_rate", 0.0))
            volatility = "low" if win_rate > 50.0 else "high"
            
            # Clamp weight between 0.5 and 1.5
            clamped_weight = max(0.5, min(1.5, weight))
            
            self.league_weights[league] = {
                "weight": round(float(clamped_weight), 2),
                "volatility": volatility,
                "min_edge": min_edge,
                "roi_observed": roi,
                "last_calibrated": datetime.now().isoformat()
            }
        
        try:
            with open(STRATEGY_CONFIG, 'w') as f:
                json.dump(self.league_weights, f, indent=4)
        except Exception as e:
            print(f"Error saving strategy config: {e}")

    def get_alpha_funnel_evaluation(self, match_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        The Alpha Funnel: Separates News-driven moves from Pure Syndicate moves.
        """
        metrics = match_data.get("alpha_metrics", {})
        context = syndicate_context.get_match_context(
            str(match_data.get("home_team", "")), 
            str(match_data.get("away_team", ""))
        )
        ctx_status = context.get("status", "Neutral")
        
        alpha_moves = []
        for key, m in metrics.items():
            z = m.get("z_score", 0.0)
            v = m.get("velocity_pct", 0.0)
            
            # Alpha Move Threshold: Z < -2.5 or Velocity > 4%
            if z <= -2.5 or v >= 4.0:
                is_pure = ctx_status == "Neutral"
                alpha_moves.append({
                    "market": key,
                    "z_score": z,
                    "velocity": v,
                    "is_pure": is_pure,
                    "explanation": context.get("reason") if not is_pure else "None FOUND (Pure Syndicate)"
                })
        
        # Sort by importance (Z-Score magnitude)
        alpha_moves.sort(key=lambda x: x["z_score"])
        
        return {
            "match": f"{match_data.get('home_team')} vs {match_data.get('away_team')}",
            "alpha_moves": alpha_moves,
            "has_pure_alpha": any(m["is_pure"] for m in alpha_moves),
            "context_status": ctx_status
        }

    def evaluate_alpha_mega_opportunity(self, match_data: Dict[str, Any], alpha_move: Dict[str, Any]) -> Dict[str, Any]:
        """
        The 'Apogee' Evaluator: Validates an Alpha Move using ALL available models.
        """
        # 1. ALPHA COMPONENT (Market Pressure)
        z = alpha_move.get("z_score", 0.0)
        v = alpha_move.get("velocity", 0.0)
        alpha_score = min(1.0, (abs(z)/5.0) * 0.7 + (v/10.0) * 0.3)
        
        # 2. CONTEXT COMPONENT (News Check)
        is_pure = alpha_move.get("is_pure", False)
        context_weight = 1.0 if is_pure else 0.4
        
        # 3. ELO COMPONENT (Fundamental Strength)
        sport_type = match_data.get("sport_type") or ("basketball" if "NBA" in str(match_data.get("league","")) else "football")
        h_elo = elo_engine.get_rating(match_data.get("home_team"))
        a_elo = elo_engine.get_rating(match_data.get("away_team"))
        p_h_elo, p_d_elo, p_a_elo = elo_engine.get_probabilities(h_elo, a_elo, sport_type=sport_type)
        
        # 4. POISSON COMPONENT (Score Probability)
        def prob_poisson(l, k):
            return (l**k * math.exp(-l)) / math.factorial(k)
            
        xg_h = float(match_data.get("xg_home") or 1.25)
        xg_a = float(match_data.get("xg_away") or 1.15)
        
        p_h_poi, p_d_poi, p_a_poi = 0.0, 0.0, 0.0
        for h in range(7):
            for a in range(7):
                prob = prob_poisson(xg_h, h) * prob_poisson(xg_a, a)
                if h > a: p_h_poi += prob
                elif h == a: p_d_poi += prob
                else: p_a_poi += prob
        
        # 5. MONTE CARLO COMPONENT (Statistical Stability)
        is_football = "football" in str(sport_type).lower()
        if is_football:
            mc_results = run_monte_carlo_simulation(
                xg_home=xg_h, xg_away=xg_a, 
                league_id=int(match_data.get("league_id") or 0),
                num_simulations=5000 
            )
            p_h_mc = mc_results["1x2"]["home"]
            p_d_mc = mc_results["1x2"]["draw"]
            p_a_mc = mc_results["1x2"]["away"]
        else:
            # Fallback for Basketball: Use Elo as base for MC
            p_h_mc, p_d_mc, p_a_mc = p_h_elo, p_d_elo, p_a_elo
            mc_results = {"predicted_score": "N/A", "advanced_metrics": {"stability_score": 0.5}}

        # 6. LSM COMPONENT (Least Squares Monte Carlo Calibration)
        from ai_tools.lsm_engine import lsm_engine
        
        market = alpha_move.get("market", "").lower()
        side_pref = "Home" if "home" in market else "Away" if "away" in market else "Draw"
        
        p_base = p_h_mc if side_pref == "Home" else p_a_mc if side_pref == "Away" else p_d_mc
        p_lsm = lsm_engine.calibrate_probability(
            mc_prob=p_base,
            z_score=z,
            velocity=v
        )
        
        # 7. ENSEMBLE SYNERGY (Does the move align with models?)
        model_agreement = []
        
        # Check alignment
        if side_pref == "Home":
            if p_h_elo > 0.45: model_agreement.append("Elo")
            if is_football and p_h_poi > 0.45: model_agreement.append("Poisson")
            if p_h_mc > 0.45: model_agreement.append("MonteCarlo")
            if p_lsm > 0.50: model_agreement.append("LSM")
        elif side_pref == "Away":
            if p_a_elo > 0.40: model_agreement.append("Elo")
            if is_football and p_a_poi > 0.40: model_agreement.append("Poisson")
            if p_a_mc > 0.40: model_agreement.append("MonteCarlo")
            if p_lsm > 0.45: model_agreement.append("LSM")
            
        # Mega Index V2 (4-Model Ensemble)
        # Weighting: Alpha(30%) + Models(50%) + Context(20%)
        num_models = 4 if is_football else 3
        model_score = (len(model_agreement) / float(num_models)) * 0.5 
        mega_index = (alpha_score * 0.3) + model_score + (context_weight * 0.2)
        
        return {
            "mega_index": round(mega_index * 100, 1),
            "model_agreement": model_agreement,
            "pure_alpha": is_pure,
            "predicted_score": mc_results.get("predicted_score"),
            "stability": mc_results.get("advanced_metrics", {}).get("stability_score", 0.5),
            "lsm_calibrated_prob": round(p_lsm, 4)
        }

    def generate_best_alpha_combos(self, all_matches: List[Dict[str, Any]], count: int = 3) -> List[Dict[str, Any]]:
        """
        Generates the 'Best Combos' by selecting Pure Alpha moves and validating them with the Mega-Evaluator.
        """
        mega_picks = []
        for match in all_matches:
            eval_ = self.get_alpha_funnel_evaluation(match)
            for move in eval_["alpha_moves"]:
                # Evaluate with Mega-Engineering
                mega_data = self.evaluate_alpha_mega_opportunity(match, move)
                
                mega_picks.append({
                    "match": eval_["match"],
                    "market": move["market"],
                    "z_score": move["z_score"],
                    "velocity": move["velocity"],
                    "mega_index": mega_data["mega_index"],
                    "agreement": mega_data["model_agreement"],
                    "predicted_score": mega_data["predicted_score"],
                    "id": match.get("id"),
                    "is_pure": move["is_pure"]
                })
        
        # Rank by Mega Index (The combination of Market + Fundamental + Simulation)
        mega_picks.sort(key=lambda x: x["mega_index"], reverse=True)
        
        # Group into Combos (e.g., MEGA DUO or ALPHA TREBLE)
        combos = []
        
        # 1. SOLO ALPHA (New: support single high-confidence picks)
        if len(mega_picks) == 1:
            combos.append({
                "type": "SOLO ALPHA (Apogee)",
                "picks": mega_picks,
                "avg_confidence": mega_picks[0]["mega_index"],
                "agreement_level": "Elite" if len(mega_picks[0]["agreement"]) >= 3 else "High"
            })
            
        # 2. COMBOS
        if len(mega_picks) >= 2:
            combos.append({
                "type": "MEGA DUO (Apogee)",
                "picks": mega_picks[:2],
                "avg_confidence": round(sum(p["mega_index"] for p in mega_picks[:2]) / 2, 1),
                "agreement_level": "Elite" if len(mega_picks[0]["agreement"]) >= 4 else "High"
            })
            
        if len(mega_picks) >= 3:
            combos.append({
                "type": "ULTIMATE TREBLE",
                "picks": mega_picks[:3],
                "avg_confidence": round(sum(p["mega_index"] for p in mega_picks[:3]) / 3, 1),
                "agreement_level": "Elite"
            })
            
        return combos

    def get_syndicate_evaluation(self, match_data: Dict[str, Any], steamer_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        # ... (rest of the existing method)
        """
        Elite Syndicate Analysis Pipeline.
        1. DATA: Cross-market EV Scan (1X2, DC, DNB, O/U, BTTS)
        2. CONTEXT: Confidence Filter (Threshold >= 70%)
        3. MARKET: Sharp Signal Harmony (Detect contradictions)
        """
        proba = match_data.get("proba", {})
        odds = match_data.get("odds", {})
        ssi = match_data.get("ssi_score", 0)
        
        # 1. EVALUATE ALL MARKETS FOR HIGHEST EV
        potential_bets = []
        
        # 1.1 Match Result (1X2)
        for side, label in [("home_win", "Home"), ("draw", "Draw"), ("away_win", "Away")]:
            p = proba.get(side, 0)
            o = odds.get(side, 0)
            if p > 0 and o > 1.0:
                edge = (p * o) - 1
                potential_bets.append({"type": label, "prob": p, "odds": o, "edge": edge})
        
        # 1.2 DC & DNB (Derived if not in odds)
        p_h, p_d, p_a = proba.get("home_win", 0), proba.get("draw", 0), proba.get("away_win", 0)
        p_dc1x = p_h + p_d
        p_dcx2 = p_d + p_a
        p_dnbh = p_h / (p_h + p_a) if (p_h + p_a) > 0 else 0
        p_dnba = p_a / (p_h + p_a) if (p_h + p_a) > 0 else 0
        
        market_bets = [
            ("dc_1x", "DC 1X", p_dc1x), ("dc_x2", "DC X2", p_dcx2),
            ("dnb_home", "DNB Home", p_dnbh), ("dnb_away", "DNB Away", p_dnba)
        ]
        for key, label, p in market_bets:
            o = odds.get(key, 0)
            if p > 0 and o > 1.0:
                edge = (p * o) - 1
                potential_bets.append({"type": label, "prob": p, "odds": o, "edge": edge})
                
        # 1.3 Totals & BTTS
        for key, label in [("over25", "Over 2.5"), ("under25", "Under 2.5"), ("btts_yes", "BTTS Yes")]:
            p = match_data.get(key, 0) if key != "btts_yes" else match_data.get("btts", 0)
            o = odds.get(key, 0)
            if p > 0 and o > 1.0:
                edge = (p * o) - 1
                potential_bets.append({"type": label, "prob": p, "odds": o, "edge": edge})

        # SORT BY EV
        potential_bets.sort(key=lambda x: x["edge"], reverse=True)
        top_bet = potential_bets[0] if potential_bets else None
        
        # 2. APPLY ELITE FILTERS & CONTEXTUAL OVERRIDE
        context = syndicate_context.get_match_context(
            str(match_data.get("home_team", "")), 
            str(match_data.get("away_team", ""))
        )
        ctx_status = context.get("status", "Neutral")
        
        decision = "NO BET – Market is efficient"
        top_prob = float(top_bet["prob"]) if top_bet else 0
        confidence = round((float(ssi) * 0.4) + (top_prob * 100 * 0.6), 1)
        
        # Apply Contextual Bonuses
        if ctx_status == "Critical":
            confidence += 30
        elif ctx_status == "High":
            confidence += 15
        
        confidence = min(100.0, confidence)
        
        # PER-LEAGUE CALIBRATION
        league_name = match_data.get("league_name") or match_data.get("league") or "Unknown"
        config = self.get_league_config(str(league_name))
        min_edge = float(config.get("min_edge", 0.05))
        is_calibrated = "roi_observed" in config
        
        ev_val = float(top_bet["edge"]) if top_bet else 0
        ev_ok = ev_val >= min_edge
        
        # DYNAMIC THRESHOLD: Elite Syndicate prioritizes Mispricing (Value)
        # We allow lower probability if the edge is massive (Market Inefficiency)
        # 1. Standard: 70% confidence
        # 2. High Value: 60% confidence if EV > 10%
        # 3. Aggressive Value: 50% confidence if EV > 15%
        # 4. Longshot Value (Draws): 45% confidence if EV > 20%
        conf_ok = False
        if confidence >= 70.0:
            conf_ok = True
        elif confidence >= 60.0 and ev_val >= 0.10:
            conf_ok = True
        elif confidence >= 50.0 and ev_val >= 0.15:
            conf_ok = True
        elif confidence >= 45.0 and ev_val >= 0.20:
            conf_ok = True
        
        # 3. MARKET HARMONY (MARKET SIGNAL) — pick EV max vs steamers
        market_signal = "Neutral"
        contradiction = False
        if steamer_data and top_bet:
            drop_h = float(steamer_data.get("drop_home", 0))
            drop_a = float(steamer_data.get("drop_away", 0))
            tt = str(top_bet["type"])

            if "Home" in tt and drop_a > 0.07:
                market_signal = "Against (Contradiction)"
                contradiction = True
            elif "Away" in tt and drop_h > 0.07:
                market_signal = "Against (Contradiction)"
                contradiction = True
            elif ("Home" in tt and drop_h > 0.05) or ("Away" in tt and drop_a > 0.05):
                market_signal = "Sharp (Aligned)"
            elif drop_h > 0.05 or drop_a > 0.05:
                market_signal = "Sharp Move (Unrelated)"

        # 3.1 ELITE REAL-TIME STEAMER DETECTION (Port 8001)
        elite_steamer = False
        elite_drop = 0.0
        m_id = str(match_data.get("id") or "")
        h_name = match_data.get("home_team")
        a_name = match_data.get("away_team")
        if m_id:
            live_h = live_odds_client.get_match_history_sync(m_id, h=h_name, a=a_name)
            if live_h:
                # Find significant drops in the last 15-30 min intercepted by monitor
                hist = live_h.get("history", [])
                latest = live_h.get("latest", {})
                if len(hist) > 1:
                    ref_odds = hist[0][1]
                    tt = str(top_bet["type"]) if top_bet else ""
                    for side_key, side_label in [("home", "Home"), ("away", "Away")]:
                        o1, o2 = ref_odds.get(side_key), latest.get(side_key)
                        if o1 and o2 and o1 > o2:
                            d = (o1 - o2) / o1
                            if d > 0.03: # 3% drop minimum
                                elite_drop = d
                                if side_label in tt:
                                    elite_steamer = True
                                    market_signal = "Elite Sharp (Aligned)"

        # 3b VETO MOTEUR 1X2 vs STEAMER (info terrain proxy) — seulement si le syndicat cible un marché "résultat"
        engine_side = _parse_engine_side_1x2(match_data)
        engine_vs_steamer_conflict = False
        if steamer_data and engine_side:
            dh = float(steamer_data.get("drop_home", 0))
            da = float(steamer_data.get("drop_away", 0))
            if engine_side == "HOME" and da > 0.07:
                engine_vs_steamer_conflict = True
            elif engine_side == "AWAY" and dh > 0.07:
                engine_vs_steamer_conflict = True

        outcome_family_veto = bool(
            top_bet and engine_vs_steamer_conflict and _pick_is_outcome_family(top_bet["type"])
        )
        
        # 3.2 CONTEXTUAL & VALUE TRAP VETO
        context_veto = False
        context_reason_veto = ""
        
        if ctx_status in ["Value_Trap", "Risky"]:
            context_veto = True
            context_reason_veto = f"Contextual Veto: {ctx_status} ({context.get('reason')})"
        
        # Automatic Value Trap: massive edge but tiny odds (bookmaker caught up or trap)
        if top_bet and top_bet['odds'] < 1.35 and ev_val > 0.10:
            context_veto = True
            context_reason_veto = "Value Trap: Odds too low for the detected movement"

        block_bet = contradiction or outcome_family_veto or context_veto

        if ev_ok and conf_ok and not block_bet:
            decision = f"BET – Elite Value on {top_bet['type']}"
        elif context_veto:
            decision = f"NO BET – {context_reason_veto}"
        elif contradiction:
            decision = "NO BET – Market movement contradicts model"
        elif outcome_family_veto:
            decision = "NO BET – Moteur 1X2 contredit par le mouvement marché (steamer)"

        # 4. REASONING & RISK
        reasoning = []
        risk_factors = []
        
        if top_bet:
            top_edge = float(top_bet["edge"])
            top_odds = float(top_bet["odds"])
            
            # Format EV string without double symbols (+-)
            ev_sign = "+" if top_edge >= 0 else ""
            reasoning.append(f"Highest EV detected on {top_bet['type']} ({ev_sign}{top_edge*100:.1f}%)")
            
            if ssi > 85: reasoning.append("Structural match stability is high (SSI > 85).")
            if market_signal == "Sharp (Aligned)": reasoning.append("Professional money flow aligns with model prediction.")
            if elite_steamer: reasoning.append(f"🔥 ELITE STEAMER DETECTED: Price dropped {elite_drop*100:.1f}% in real-time.")
            
            if ctx_status != "Neutral":
                reasoning.append(f"Contextual Alert ({ctx_status}): {context.get('reason')}")
            
            # Additional Triage for Efficient Markets
            if top_edge < 0 and top_edge > -0.05:
                reasoning.append("Market is highly efficient (Model aligns with Bookmaker prices).")
            elif top_edge <= -0.05:
                reasoning.append("High Bookmaker Margin detected (Overround eating all value).")

            if top_odds > 2.5: risk_factors.append("High variance underdog market.")
            if ssi < 60: risk_factors.append("Medium-high chaos index (data instability).")
            if market_signal == "Against (Contradiction)": risk_factors.append("Market is actively fading the model pick.")
            if outcome_family_veto:
                risk_factors.append("Veto trader: cible résultat alors que le moteur 1X2 est contredit par les steamers.")

        def _pick_aligns_engine(side: Optional[str], pick_type: Optional[str]) -> Optional[bool]:
            if not side or not pick_type:
                return None
            t = str(pick_type)
            if not _pick_is_outcome_family(t):
                return None
            if side == "HOME":
                return bool("Home" in t or "DNB Home" in t or "DC 1X" in t)
            if side == "AWAY":
                return bool("Away" in t or "DNB Away" in t or "DC X2" in t)
            if side == "DRAW":
                return "Draw" in t
            return False

        rec_side = match_data.get("recommended_side") or {}
        engine_display = str(rec_side.get("label") or "")
        if not engine_display and engine_side:
            engine_display = {"HOME": "Victoire Domicile", "DRAW": "Match Nul", "AWAY": "Victoire Extérieur"}.get(engine_side, engine_side)
        engine_p, engine_edge = (0.0, 0.0)
        if engine_side:
            engine_p, engine_edge = _proba_edge_for_side(match_data, engine_side)

        picks_align = _pick_aligns_engine(engine_side, top_bet["type"] if top_bet else None)

        event_layer: Dict[str, Any] = {}
        try:
            from ai_tools.syndicate_event_features import build_event_layer_for_match

            event_layer = build_event_layer_for_match(match_data)
        except Exception:
            event_layer = {"available": False, "reason": "event_layer_unavailable"}

        final_decision = "BET" if (ev_ok and conf_ok and not block_bet) else "NO BET"

        return {
            "match": f"{match_data.get('home_team')} vs {match_data.get('away_team')}",
            "best_bet": top_bet,
            "all_scanned": potential_bets[:5], # Return top 5 for UI Triage
            "best_market": "Mixed" if top_bet else "N/A",
            "best_pick": top_bet["type"] if top_bet else "N/A",
            "ev": round(float(top_bet["edge"]) * 100, 2) if top_bet else 0,
            "confidence": confidence,
            "odd": float(top_bet["odds"]) if top_bet else 0,
            "market_signal": market_signal,
            "market_action": _market_action_code(market_signal),
            "decision": decision,
            "final_decision": final_decision,
            "edge_detected": round(float(ev_val), 4),
            "engine_opinion": engine_side,
            "engine_opinion_label": engine_display or None,
            "engine_proba_1x2": round(engine_p, 4) if engine_side else None,
            "engine_edge_1x2": round(engine_edge, 4) if engine_side else None,
            "engine_vs_steamer_conflict": engine_vs_steamer_conflict,
            "outcome_family_veto": outcome_family_veto,
            "syndicate_agrees_with_engine_1x2": picks_align,
            "engine_vs_syndicate": {
                "engine_opinion": engine_side,
                "engine_label": engine_display or None,
                "engine_proba": round(engine_p, 4) if engine_side else None,
                "engine_edge": round(engine_edge, 4) if engine_side else None,
                "trader_best_pick": top_bet["type"] if top_bet else None,
                "trader_edge_decimal": round(float(ev_val), 4),
                "market_action": _market_action_code(market_signal),
                "final_decision": final_decision,
                "same_direction_as_engine_1x2": picks_align,
            },
            "reasoning": reasoning,
            "risk_factors": risk_factors,
            "context": context,
            "is_calibrated": is_calibrated,
            "min_edge_applied": min_edge,
            "timestamp": datetime.now().isoformat(),
            "event_layer": event_layer,
        }

strategy_engine = StrategyEngine()

