import os
import sys
import json
import time

# Ensure backend path is included
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(BASE_DIR)

print("🔍 SYSTEM DIAGNOSTIC — PHASE 7 INTEGRITY")
print("=========================================")

# 1. Test Model Loading
print("\n[1/3] Checking AI Models...")
try:
    import pickle
    model_path = os.path.join(BASE_DIR, "xgboost_model.pkl")
    with open(model_path, "rb") as f:
        bundle = pickle.load(f)
    print(f"✅ XGBoost V4 Bundle Loaded (Precision H: {bundle.get('precision_h', 0)*100:.1f}%)")
    print(f"   Features in use: {len(bundle.get('features', []))}")
except Exception as e:
    print(f"❌ XGBoost Error: {e}")

# 2. Test Analysis Logic (Mock/Static check)
print("\n[2/3] Verifying Inference Chain (Poisson + XGB V4)...")
from main import get_poisson_probs

# Mock some stats for a fake match
h_xg, a_xg = 2.0, 1.2
p_h, p_d, p_a = get_poisson_probs(h_xg, a_xg)
print(f"📊 Poisson Engine working: HT {p_h:.2f} | D {p_d:.2f} | AT {p_a:.2f}")

if p_h > 0.4 and p_h > p_a:
    print("✅ Poisson Logic: Correctly identifies favorite for 2.0 vs 1.2 xG")
else:
    print("❌ Poisson Logic: Probabilities seem miscalibrated.")

# 3. Test API Data Freshness
print("\n[3/3] Checking Match Data Store...")
matches_file = os.path.join(BASE_DIR, "current_matches.json")
if os.path.exists(matches_file):
    with open(matches_file, "r", encoding="utf-8") as f:
        matches = json.load(f)
    print(f"✅ current_matches.json exists: {len(matches)} fixtures tracked.")
    if len(matches) > 0:
        first = matches[0]
        print(f"   Sample: {first.get('home_team')} vs {first.get('away_team')} ({first.get('date')})")
        if "nn_market_signals" in first:
            print(f"   AI Signal Detected: {first['nn_market_signals'].get('action_text', 'N/A')}")
        else:
            print("⚠️ No AI signals found in first match. Might need fresh analysis.")
else:
    print("❌ current_matches.json NOT FOUND.")

print("\n=========================================")
print("✅ DIAGNOSTIC COMPLETE")

