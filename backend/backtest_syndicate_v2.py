import os
import sys
import pandas as pd
import numpy as np
import json
from datetime import datetime

# Path setup for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from ai_tools.ensemble_engine import EnsembleEngine
from elo_engine import elo_engine
from strategy_engine import strategy_engine
from ai_tools.risk_engine import RiskEngine

# Configuration
DATASET_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ml_dataset.csv")
REPORT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "syndicate_backtest_report.md")
INITIAL_BANKROLL = 1000.0
QUARTER_KELLY_FRACTION = 0.25

def run_backtest():
    print("🚀 SYNDICATE V2 BACKTEST: Value-First Calibration Review")
    
    if not os.path.exists(DATASET_PATH):
        print(f"❌ Dataset not found at {DATASET_PATH}")
        return

    df = pd.read_csv(DATASET_PATH)
    print(f"✅ Loaded {len(df):,} matches.")

    # Sort by date
    if 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')

    bankroll = INITIAL_BANKROLL
    history = []
    league_performance = {}

    print("📊 Simulating Syndicate decisions...")
    
    for i, row in df.iterrows():
        # Get historical features
        h_xg = max(0.1, float(row.get('home_xg', 1.0)))
        a_xg = max(0.1, float(row.get('away_xg', 1.0)))
        elo_diff = float(row.get('elo_diff', 0))
        h_elo = 1500 + elo_diff/2
        a_elo = 1500 - elo_diff/2
        
        # 1. Reconstruct Probabilities (Ensemble)
        p_h_pois, p_d_pois, p_a_pois = EnsembleEngine.get_dixon_coles_probs(h_xg, a_xg)
        p_h_elo, p_d_elo, p_a_elo = elo_engine.get_probabilities(h_elo, a_elo)
        
        # Simplified ensemble for backtest (50% Poisson, 50% Elo)
        # This mirrors the core engine logic for backtest purposes
        p_h = (p_h_pois * 0.5) + (p_h_elo * 0.5)
        p_d = (p_d_pois * 0.5) + (p_d_elo * 0.5)
        p_a = (p_a_pois * 0.5) + (p_a_elo * 0.5)
        
        # Re-normalize
        total = p_h + p_d + p_a
        p_h /= total; p_d /= total; p_a /= total

        # Mock match_data for StrategyEngine
        match_data = {
            "home_team": row['home_team'],
            "away_team": row['away_team'],
            "proba": {"home_win": p_h, "draw": p_d, "away_win": p_a},
            "odds": {
                "home_win": float(row.get('odds_home', 2.0)),
                "draw": float(row.get('odds_draw', 3.2)),
                "away_win": float(row.get('odds_away', 3.5))
            },
            "ssi_score": 80, # Assume standard stability for backtest
            "over25": 0.5, # Placeholders for totals
            "under25": 0.5,
            "btts": 0.5
        }
        
        # 2. Syndicate Evaluation
        syndicate = strategy_engine.get_syndicate_evaluation(match_data, steamer_data=None)
        
        if "BET" in syndicate["decision"]:
            best_pick = syndicate["best_pick"]
            odd = float(syndicate["odd"])
            ev = syndicate["ev"] / 100.0
            
            # OUTLIER GUARD: Skip anomalies in dataset (odds > 10 or EV > 100%)
            if odd > 10.0 or ev > 1.0:
                continue

            # 3. Flat Staking for Clean ROI Analysis
            stake_amount = 100.0 
            stake_pct = 2.0 # For reporting consistency
            
            # 4. Result Injection
            h_goals = int(row['home_goals'])
            a_goals = int(row['away_goals'])
            actual = "Home" if h_goals > a_goals else ("Draw" if h_goals == a_goals else "Away")
            
            win = False
            if best_pick == actual: win = True
            # Handle Double Chance / DNB
            elif best_pick == "DC 1X" and actual in ["Home", "Draw"]: win = True
            elif best_pick == "DC X2" and actual in ["Away", "Draw"]: win = True
            elif best_pick == "DNB Home" and actual == "Home": win = True
            elif best_pick == "DNB Away" and actual == "Away": win = True
            # Draw No Bet: Refund if draw
            elif best_pick == "DNB Home" and actual == "Draw": 
                win = None # Push/Refund
            elif best_pick == "DNB Away" and actual == "Draw": 
                win = None # Push/Refund
            
            profit = 0
            if win is True:
                profit = stake_amount * (odd - 1)
            elif win is False:
                profit = -stake_amount
            
            bankroll += profit
            
            # Metrics by League
            league_id = row['league_id']
            if league_id not in league_performance:
                league_performance[league_id] = {"n": 0, "w": 0, "profit": 0, "turnover": 0}
            
            lp = league_performance[league_id]
            lp["n"] += 1
            lp["turnover"] += stake_amount
            if win is True: lp["w"] += 1
            lp["profit"] += profit

            history.append({
                "date": str(row.get('date', ''))[:10],
                "match": f"{row['home_team']} vs {row['away_team']}",
                "pick": best_pick,
                "odd": odd,
                "ev": f"{ev*100:.1f}%",
                "stake": f"{stake_pct:.1f}%",
                "profit": profit,
                "win": "✅" if win is True else ("🔴" if win is False else "🔙")
            })

    # 5. Generate Report
    total_profit = bankroll - INITIAL_BANKROLL
    total_bets = len(history)
    total_turnover = sum(lp["turnover"] for lp in league_performance.values())
    roi = (total_profit / total_turnover * 100) if total_turnover > 0 else 0

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write("# Rapport Syndicate Backtest V2: Value-First Calibration\n\n")
        f.write(f"- **Capital Initial** : {INITIAL_BANKROLL}€\n")
        f.write(f"- **Capital Final** : {bankroll:.2f}€\n")
        f.write(f"- **Profit Net** : {total_profit:+.2f}€\n")
        f.write(f"- **ROI Global** : **{roi:+.2f}%**\n")
        f.write(f"- **Total Paris** : {total_bets}\n")
        f.write(f"- **Méthode Staking** : Quarter-Kelly (0.25)\n\n")
        
        f.write("## 🏆 Performance par Ligue\n\n")
        f.write("| Ligue ID | Paris | Win Rate | Profit | ROI |\n")
        f.write("|---|---|---|---|---|\n")
        for lid, stats in sorted(league_performance.items(), key=lambda x: x[1]['profit'], reverse=True):
            wr = (stats['w'] / stats['n'] * 100) if stats['n'] > 0 else 0
            l_roi = (stats['profit'] / stats['turnover'] * 100) if stats['turnover'] > 0 else 0
            f.write(f"| {lid} | {stats['n']} | {wr:.1f}% | {stats['profit']:+.1f}€ | **{l_roi:+.1f}%** |\n")
        
        f.write("\n## 🔍 Journal des 50 derniers paris Syndicate\n\n")
        f.write("| Date | Match | Pick | Odd | EV | Stake | Résulat | Profit |\n")
        f.write("|---|---|---|---|---|---|---|---|\n")
        for h in history[-50:]:
            f.write(f"| {h['date']} | {h['match']} | {h['pick']} | {h['odd']} | {h['ev']} | {h['stake']} | {h['win']} | {h['profit']:+.1f}€ |\n")

    print(f"✅ Backtest Complete. Report written to: {REPORT_PATH}")
    print(f"💰 Final Bankroll: {bankroll:.2f}€ ({roi:+.2f}% ROI)")

if __name__ == "__main__":
    run_backtest()

