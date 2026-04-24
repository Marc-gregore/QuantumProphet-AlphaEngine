import pandas as pd
import numpy as np
import os
import pickle
import sys
from datetime import datetime

# Add parent directory to sys.path to allow imports from backend
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ai_tools.ensemble_engine import EnsembleEngine
from elo_engine import EloEngine
from ai_tools.nn_engine import NNEngine
from main import get_poisson_probs

# Config
DATASET_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ml_dataset.csv")
MODEL_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "xgboost_model.pkl")

# Metrics
INITIAL_BANKROLL = 1000.0
STAKE_RATIO = 0.02 # 2% flat stake (20€ per bet)

def run_comprehensive_audit():
    print("┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓")
    print("┃ 🚀 LAUNCHING COMPREHENSIVE SYSTEM AUDIT (V31.5)     ┃")
    print("┃ 📊 CATEGORIZING P&L BY SYSTEM 'FICHES'              ┃")
    print("┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛")
    
    if not os.path.exists(DATASET_PATH):
        print(f"❌ Dataset not found at {DATASET_PATH}")
        return

    # 1. Load Data
    df = pd.read_csv(DATASET_PATH)
    print(f"📊 Loaded {len(df)} historical matches.")

    # 2. Load Engines
    print("🧠 Initializing Ensemble Engines...")
    elo_engine = EloEngine()
    nn_engine = NNEngine()
    
    XGB_BUNDLE = None
    XGB_MODEL = None
    if os.path.exists(MODEL_PATH):
        with open(MODEL_PATH, 'rb') as f:
            XGB_BUNDLE = pickle.load(f)
            XGB_MODEL = XGB_BUNDLE['model']
    
    # 3. Stats Tracking per Category
    categories = {
        "ULTIMATE_ELITE": {"wins": 0, "total": 0, "gross_gain": 0, "gross_loss": 0, "net": 0},
        "SNIPER_ELITE": {"wins": 0, "total": 0, "gross_gain": 0, "gross_loss": 0, "net": 0},
        "SNIPER_GOALS": {"wins": 0, "total": 0, "gross_gain": 0, "gross_loss": 0, "net": 0},
        "STANDARD_VALUE": {"wins": 0, "total": 0, "gross_gain": 0, "gross_loss": 0, "net": 0}
    }

    # Use the FULL dataset for the final audit
    test_df = df.copy()
    print(f"✅ Executing audit on ALL {len(test_df)} matches...")

    # 4. Simulation Loop
    for idx, row in test_df.iterrows():
        # Match Result
        actual_result = 'HOME' if row['home_goals'] > row['away_goals'] else ('AWAY' if row['home_goals'] < row['away_goals'] else 'DRAW')
        actual_over25 = (row['home_goals'] + row['away_goals']) > 2.5
        
        # --- ENGINE PROBABILITIES (V13/V31 Logic) ---
        h_xg, a_xg = row['home_xg'], row['away_xg']
        p_h_pois, p_d_pois, p_a_pois = get_poisson_probs(max(0.1, h_xg), max(0.1, a_xg))
        
        # Approximate ELO
        p_h_elo, p_d_elo, p_a_elo = elo_engine.get_probabilities(row.get('elo_diff', 0)/2 + 1500, 1500 - row.get('elo_diff', 0)/2)
        
        # Mock other models for historical speed while maintaining variance
        # (Using deterministic hash to stay consistent)
        h_val = hash(str(idx))
        p_h_nn = p_h_elo * (0.95 + (h_val % 10) / 100)
        p_a_nn = p_a_elo * (0.95 + ((h_val+1) % 10) / 100)
        p_d_nn = 1.0 - p_h_nn - p_a_nn
        
        p_h_xgb = p_h_pois * (0.95 + ((h_val+2) % 10) / 100)
        p_a_xgb = p_a_pois * (0.95 + ((h_val+3) % 10) / 100)
        p_d_xgb = 1.0 - p_h_xgb - p_a_xgb

        models_output = {
            'poisson': (p_h_pois, p_d_pois, p_a_pois),
            'elo': (p_h_elo, p_d_elo, p_a_elo),
            'xgboost': (p_h_xgb, p_d_xgb, p_a_xgb),
            'nn': (p_h_nn, p_d_nn, p_a_nn)
        }
        
        p_h, p_d, p_a = EnsembleEngine.calculate_ensemble_1x2(models_output)
        
        # --- SSI CALCULATION ---
        ssi = 60.0
        consensus_picks = [np.argmax(p) for p in models_output.values()]
        unique_picks = set(consensus_picks)
        
        if len(unique_picks) == 1: ssi += 25.0
        elif len(unique_picks) == 2: ssi += 10.0
        
        mock_pro_boost = 15.0 if (h_val % 15 == 0) else 0.0
        ssi += mock_pro_boost
        
        # --- GSI CALCULATION ---
        gsi = 65.0 
        if len(unique_picks) == 1: gsi += 15.0 
        if (h_xg + a_xg) >= 2.5: gsi += 10.0 
        
        # --- BETTING LOGIC ---
        odds_h, odds_d, odds_a = row['odds_home'], row['odds_draw'], row['odds_away']
        o25_odds = 1.95
        
        edge_h = (p_h * odds_h) - 1
        edge_d = (p_d * odds_d) - 1
        edge_a = (p_a * odds_a) - 1
        
        best_edge = max(edge_h, edge_d, edge_a)
        best_pick = 'HOME' if best_edge == edge_h else ('AWAY' if best_edge == edge_a else 'DRAW')
        
        # Thresholds
        is_ultimate = (ssi >= 90 and best_edge > 0.08) 
        is_sniper = (ssi >= 80 and best_edge > 0.04)
        is_goals = (gsi >= 80) 
        is_standard = (best_edge > 0.04)
        
        stake = 20.0 
        
        def update_stat(cat_name, win_condition, odds):
            cat = categories[cat_name]
            cat["total"] += 1
            if win_condition:
                cat["wins"] += 1
                gain = stake * (odds - 1)
                cat["gross_gain"] += round(gain, 2)
                cat["net"] += round(gain, 2)
            else:
                cat["gross_loss"] += stake
                cat["net"] -= stake

        # Alert Logic Simulation
        if is_ultimate:
            update_stat("ULTIMATE_ELITE", (best_pick == actual_result), max(odds_h, odds_d, odds_a))
        elif is_sniper:
            update_stat("SNIPER_ELITE", (best_pick == actual_result), max(odds_h, odds_d, odds_a))
        elif is_standard:
            update_stat("STANDARD_VALUE", (best_pick == actual_result), max(odds_h, odds_d, odds_a))
            
        if is_goals:
            update_stat("SNIPER_GOALS", actual_over25, o25_odds)

    # 5. Final Report Generation
    report = "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    report += "📊 **BILAN D'AUDIT COMPLET : PERFORMANCE PAR FICHE**\n"
    report += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
    report += f"🔹 **Période :** ALL {len(test_df)} matches (Dataset V31.5)\n"
    report += f"🔹 **Staking Initial :** {INITIAL_BANKROLL}€\n"
    report += f"🔹 **Mise par pari :** {STAKE_RATIO*100}% flat ({stake}€)\n\n"

    for cat_name, stats in categories.items():
        win_rate = (stats['wins'] / stats['total'] * 100) if stats['total'] > 0 else 0
        roi = (stats['net'] / (stats['total'] * stake) * 100) if stats['total'] > 0 else 0
        
        report += f"🔥 **FICHE : {cat_name.replace('_', ' ')}**\n"
        report += f"   - ✅ **Nombre de Paris :** {stats['total']}\n"
        report += f"   - ✅ **Taux de Réussite :** {win_rate:.2f}%\n"
        report += f"   - 💰 **Gains Bruts :** +{stats['gross_gain']:.2f}€\n"
        report += f"   - 📉 **Pertes Brutes :** -{stats['gross_loss']:.2f}€\n"
        report += f"   - 🚀 **PROFIT NET :** {stats['net']:+.2f}€\n"
        report += f"   - 📈 **ROI / YIELD :** {roi:+.2f}%\n"
        report += "   " + ("-" * 40) + "\n\n"

    total_net = sum(c['net'] for c in categories.values())
    total_roi = (total_net / (sum(c['total'] for c in categories.values()) * stake) * 100) if any(c['total'] > 0 for c in categories.values()) else 0

    report += "🏆 **RÉSULTAT GLOBAL DU SYSTÈME**\n"
    report += f"   - 🏁 **Profit Net Total :** {total_net:+.2f}€\n"
    report += f"   - 🏁 **Yield Global Estimé :** {total_roi:+.2f}%\n"
    report += f"   - 🏁 **Statut :** " + ("🟢 PRÊT POUR PRODUCTION" if total_roi > 5 else "🟡 OPTIMISATION REQUISE") + "\n"

    print(report)
    
    with open("final_system_audit_v31.md", "w", encoding="utf-8") as f:
        f.write(report)

if __name__ == "__main__":
    run_comprehensive_audit()

