import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from main import run_standard_analysis
import json

def test_fallback_integrity():
    # Mock a fixture
    fixture = {
        "fixture": {"id": 12345, "date": "2026-03-18T20:00:00Z"},
        "teams": {
            "home": {"id": 99999, "name": "Fake Home"},
            "away": {"id": 88888, "name": "Fake Away"}
        },
        "league": {"id": 39, "name": "Premier League", "country": "England"},
        "_best_odds": {"home_win": 2.5, "draw": 3.2, "away_win": 2.8}
    }
    
    print("Testing analysis for a match with NO statistics (Triggering Fallback)...")
    # This should trigger get_live_stats which will return is_fallback=True because IDs don't exist in cache or API
    result = run_standard_analysis(fixture)
    
    print(f"Is Fallback: {result.get('is_fallback')}")
    print(f"Probabilities: {result.get('proba')}")
    print(f"Predicted Score: {result.get('predicted_score', {}).get('full_time')}")
    
    # Expected: is_fallback=True, proba={'home_win': 0.33, 'draw': 0.33, 'away_win': 0.34}
    # Predicted Score should NOT be 0-0 if using league average xG
    
    if result.get('is_fallback') and result.get('proba', {}).get('home_win') == 0.33:
        print("✅ SUCCESS: Backend correctly neutralized fallback probabilities.")
    else:
        print("❌ FAILURE: Backend did not neutralize probabilities for fallback match.")

if __name__ == "__main__":
    test_fallback_integrity()

