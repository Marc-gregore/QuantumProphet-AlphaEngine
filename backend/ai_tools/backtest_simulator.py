import pandas as pd
import numpy as np
import pickle
import os
from datetime import datetime

# Import Live Physics Engine
from live_engine import simulate_minute_by_minute

CSV_FILENAME = "ml_dataset.csv"
MODEL_FILENAME = "xgboost_model.pkl"
RESULTS_EXPORT = "backtest_results.csv"

# Professional Constraints
MAX_BET_SIZE = 500.0  # Realistic liquidity cap per match
INITIAL_BANKROLL = 1000.0
KELLY_FRACTION = 0.30  # 30% of full kelly (Quarter/Third Kelly)
MIN_EDGE = 0.05       # 5% Value edge required (Increased for Win Rate recovery)
MIN_PROB_REQUIRED = 0.55 # Only bet on outcomes with >55% probability
STRESS_TEST_MARGIN = 0.02 # Add extra 2% margin to bookies in 'Hard Mode'

def simulate_bookmaker_odds(row, hard_mode=False):
    """
    Simulates Asian Bookmaker odds (Pinnacle style).
    """
    # Base probabilities for a typical high-level football match
    # Home: 45%, Draw: 28%, Away: 27% (approximate historical averages)
    prob_1 = 0.45
    prob_x = 0.28
    prob_2 = 0.27
    
    # Adjust based on team strength
    home_strength = row['home_avg_gf'] + row['away_avg_ga'] + (row['home_form'] * 2)
    away_strength = row['away_avg_gf'] + row['home_avg_ga'] + (row['away_form'] * 2)
    
    # Use ELO and xG to shift probabilities
    elo_diff = row.get('elo_diff', 0)
    xg_diff = row.get('xg_diff', 0)
    
    # Shift probability by up to 30% based on stats
    shift = (elo_diff / 800.0) + (xg_diff / 1.5)
    prob_1 += shift * 0.15
    prob_2 -= shift * 0.15
    
    # Normalize
    prob_1 = max(0.05, min(prob_1, 0.85))
    prob_2 = max(0.05, min(prob_2, 0.85))
    prob_x = 1.0 - prob_1 - prob_2
    
    # Margin calculation (Pinnacle is ~2-3%, typical bookies 5-8%)
    margin = 1.03 
    if hard_mode:
        margin += STRESS_TEST_MARGIN
        
    odd_1 = 1 / (prob_1 * margin) if prob_1 > 0 else 1.01
    odd_x = 1 / (prob_x * margin) if prob_x > 0 else 1.01
    odd_2 = 1 / (prob_2 * margin) if prob_2 > 0 else 1.01
    
    return odd_1, odd_x, odd_2

def calculate_risk_metrics(returns):
    """Calculates Sharpe and Sortino ratios."""
    if not returns: return 0, 0
    
    rets = np.array(returns)
    avg_ret = np.mean(rets)
    std_dev = np.std(rets)
    
    # Sharpe Ratio (assuming 0 risk-free rate for simplicity)
    sharpe = (avg_ret / std_dev) * np.sqrt(len(rets)) if std_dev > 0 else 0
    
    # Sortino Ratio (downside risk only)
    downside_rets = rets[rets < 0]
    std_down = np.std(downside_rets) if len(downside_rets) > 0 else 0.0001
    sortino = (avg_ret / std_down) * np.sqrt(len(rets))
    
    return float(sharpe), float(sortino)

def run_backtest(hard_mode=False, shuffle=False):
    print("==================================================")
    print(f"🚀 DEEP INTEL BACKTEST V2 {'(HARD MODE)' if hard_mode else ''}")
    if shuffle: print("🎲 SHUFFLE MODE (Monte Carlo Robustness)")
    print("==================================================\n")
    
    if not os.path.exists(CSV_FILENAME) or not os.path.exists(MODEL_FILENAME):
        print("❌ Fichiers manquants.")
        return
        
    df = pd.read_csv(CSV_FILENAME)
    with open(MODEL_FILENAME, 'rb') as f:
        model = pickle.load(f)
        
    df['xg_diff'] = df['home_xg'] - df['away_xg']
    df['possession_diff'] = df['home_possession'] - df['away_possession']
    df['shots_diff'] = df['home_shots_target'] - df['away_shots_target']
    
    conditions = [
        (df['home_goals'] > df['away_goals']),
        (df['home_goals'] == df['away_goals']),
        (df['home_goals'] < df['away_goals'])
    ]
    df['actual_result'] = np.select(conditions, [2, 1, 0], default=1)
    
    features = [
        'home_form', 'away_form', 'home_avg_gf', 'away_avg_gf',
        'home_avg_ga', 'away_avg_ga', 'home_xg', 'away_xg', 'xg_diff', 
        'home_shots_target', 'away_shots_target', 'shots_diff', 'elo_diff'
    ]
    
    test_size = int(len(df) * 0.2)
    test_df = df.iloc[-test_size:].copy()
    
    if shuffle:
        test_df = test_df.sample(frac=1).reset_index(drop=True)
        
    X_test = test_df[features]
    ml_probs = model.predict_proba(X_test)
    
    bankroll = INITIAL_BANKROLL
    wins, losses = 0, 0
    total_staked = 0.0
    history = []
    per_bet_returns = []
    
    max_bankroll = INITIAL_BANKROLL
    max_drawdown = 0.0
    
    for i, (_, row) in enumerate(test_df.iterrows()):
        # ml_probs indices: 0: Away, 1: Draw, 2: Home
        ml_prob_2, ml_prob_x, ml_prob_1 = ml_probs[i]
        
        # --- MARKOV LIVE ENGINE INTEGRATION ---
        # Get stats from historic dataset features
        h_stats = {
            "possession": row.get('home_possession', 50.0),
            "shots_on_target": row.get('home_shots_target', 4.0),
            "goals_scored": row.get('home_xg', row.get('home_avg_gf', 1.5))
        }
        a_stats = {
            "possession": row.get('away_possession', 50.0),
            "shots_on_target": row.get('away_shots_target', 4.0),
            "goals_scored": row.get('away_xg', row.get('away_avg_gf', 1.2))
        }
        
        # Run Physics Simulation (Minute by Minute)
        mc_res = simulate_minute_by_minute(h_stats, a_stats, num_simulations=5000)
        
        # PRO BLEND: 40% XGBoost, 60% Live Engine Physics
        p_1 = (ml_prob_1 * 0.4) + (mc_res['1x2']['home'] * 0.6)
        p_x = (ml_prob_x * 0.4) + (mc_res['1x2']['draw'] * 0.6)
        p_2 = (ml_prob_2 * 0.4) + (mc_res['1x2']['away'] * 0.6)
        
        odd_1, odd_x, odd_2 = simulate_bookmaker_odds(row, hard_mode)
        
        edges = {
            "HOME": (p_1 * odd_1) - 1,
            "DRAW": (p_x * odd_x) - 1,
            "AWAY": (p_2 * odd_2) - 1
        }
        
        best_bet = max(edges, key=edges.get)
        edge = edges[best_bet]
        
        # Get blended prob
        if best_bet == "HOME": target_prob = p_1
        elif best_bet == "AWAY": target_prob = p_2
        else: target_prob = p_x
        
        if edge > MIN_EDGE and target_prob > MIN_PROB_REQUIRED:
            # Bet Details
            if best_bet == "HOME": target_odd, result_idx = odd_1, 2
            elif best_bet == "AWAY": target_odd, result_idx = odd_2, 0
            else: target_odd, result_idx = odd_x, 1
            
            # Kelly Sizing
            full_kelly = edge / (target_odd - 1) if target_odd > 1 else 0
            stake = bankroll * (full_kelly * KELLY_FRACTION)
            
            # Liquidity Cap & Security Cap
            stake = min(stake, MAX_BET_SIZE)
            stake = min(stake, bankroll * 0.05) # Never more than 5% of active roll
            
            if stake < 1.0: continue # Skip tiny bets
            
            total_staked += stake
            bet_won = row['actual_result'] == result_idx
            
            net_profit = (stake * target_odd) - stake if bet_won else -stake
            bankroll += net_profit
            per_bet_returns.append(net_profit / stake)
            
            if bet_won: wins += 1
            else: losses += 1
            
            # Track Performance
            max_bankroll = max(max_bankroll, bankroll)
            dd = (max_bankroll - bankroll) / max_bankroll
            max_drawdown = max(max_drawdown, dd)
            
            history.append({
                "match": f"{row['home_team']} vs {row['away_team']}",
                "bet": best_bet,
                "odd": round(target_odd, 2),
                "stake": round(stake, 2),
                "result": "WIN" if bet_won else "LOSS",
                "profit": round(net_profit, 2),
                "bankroll": round(bankroll, 2)
            })

    # Summary Stats
    sharpe, sortino = calculate_risk_metrics(per_bet_returns)
    total_bets = wins + losses
    roi = ((bankroll - INITIAL_BANKROLL) / total_staked) * 100 if total_staked > 0 else 0
    yield_val = ((bankroll - INITIAL_BANKROLL) / INITIAL_BANKROLL) * 100
    
    print(f"📊 RESULTATS ({total_bets} PARIS) :")
    print(f"  Bankroll Finale  : {bankroll:.2f} € ({yield_val:+.2f}%)")
    print(f"  ROI sur Volume   : {roi:.2f}%")
    print(f"  Max Drawdown     : {max_drawdown*100:.1f}%")
    print(f"  Sharpe Ratio     : {sharpe:.2f}")
    print(f"  Sortino Ratio    : {sortino:.2f}")
    print(f"  Win Rate         : {(wins/total_bets)*100:.1f}%")
    
    # Export History
    pd.DataFrame(history).to_csv(RESULTS_EXPORT, index=False)
    print(f"\n✅ Historique exporté dans '{RESULTS_EXPORT}'")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--hard", action="store_true", help="Stress test (Bookie margin +2%%)")
    parser.add_argument("--shuffle", action="store_true", help="Random match order")
    args = parser.parse_args()
    
    run_backtest(hard_mode=args.hard, shuffle=args.shuffle)

