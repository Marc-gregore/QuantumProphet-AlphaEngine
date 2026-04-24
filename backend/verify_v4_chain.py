import os
import sys
import json
import numpy as np

# Mocking parts of main.py to test the inference logic
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(BASE_DIR)

from main import get_poisson_probs

def test_inference_logic():
    print("ðŸ”¬ Testing Phase 7 Inference Logic...")
    
    # Mock data
    h_xg = 1.8
    a_xg = 1.2
    elo_diff = 150
    h_stats = {'form': 0.7, 'goals_scored': 1.6, 'goals_conceded': 0.9, 'shots_on_target': 5.5, 'rest_days': 5}
    a_stats = {'form': 0.4, 'goals_scored': 1.1, 'goals_conceded': 1.5, 'shots_on_target': 3.2, 'rest_days': 4}
    steamer_data = {'drop_home': 0.05, 'drop_away': 0}
    league_id = 39 # EPL
    
    # 1. Poisson Features
    p_h, p_d, p_a = get_poisson_probs(h_xg, a_xg)
    agreement = 1 if (h_xg > a_xg and elo_diff > 0) else 0
    
    print(f"   Poisson Check: H={p_h:.3f}, D={p_d:.3f}, A={p_a:.3f}")
    print(f"   Agreement Check: {agreement}")
    
    # 2. Bundle Check
    import pickle
    model_path = os.path.join(BASE_DIR, "xgboost_model.pkl")
    with open(model_path, "rb") as f:
        bundle = pickle.load(f)
    
    model = bundle.get('model')
    model_features = bundle.get('features', [])
    print(f"   Model features: {model_features}")
    
    # Construct features as main.py does
    final_features = []
    for f_name in model_features:
        if f_name == 'home_form': final_features.append(h_stats.get('form', 0.5))
        elif f_name == 'away_form': final_features.append(a_stats.get('form', 0.5))
        elif f_name == 'home_avg_gf': final_features.append(h_stats.get('goals_scored', 1.0))
        elif f_name == 'away_avg_gf': final_features.append(a_stats.get('goals_scored', 1.0))
        elif f_name == 'home_avg_ga': final_features.append(h_stats.get('goals_conceded', 1.0))
        elif f_name == 'away_avg_ga': final_features.append(a_stats.get('goals_conceded', 1.0))
        elif f_name == 'home_xg': final_features.append(h_xg)
        elif f_name == 'away_xg': final_features.append(a_xg)
        elif f_name == 'xg_diff': final_features.append(h_xg - a_xg)
        elif f_name == 'home_shots_target': final_features.append(h_stats.get('shots_on_target', 4.0))
        elif f_name == 'away_shots_target': final_features.append(a_stats.get('shots_on_target', 4.0))
        elif f_name == 'elo_diff': final_features.append(elo_diff)
        elif f_name == 'league_encoded': final_features.append(0) # Proxy
        elif f_name == 'poisson_h': final_features.append(p_h)
        elif f_name == 'poisson_d': final_features.append(p_d)
        elif f_name == 'poisson_a': final_features.append(p_a)
        elif f_name == 'agreement_elo_poisson': final_features.append(agreement)
        elif f_name == 'drop_home': final_features.append(steamer_data.get("drop_home", 0))
        elif f_name == 'drop_away': final_features.append(steamer_data.get("drop_away", 0))
        elif f_name == 'h2h_edge': final_features.append(0.0)
        elif f_name == 'rest_days_home': final_features.append(h_stats.get('rest_days', 7.0))
        elif f_name == 'rest_days_away': final_features.append(a_stats.get('rest_days', 7.0))
    
    features_arr = np.array([final_features])
    probs = model.predict_proba(features_arr)[0]
    print(f"âœ… Full Inference Test Success! Probs: {probs}")

if __name__ == "__main__":
    test_inference_logic()

