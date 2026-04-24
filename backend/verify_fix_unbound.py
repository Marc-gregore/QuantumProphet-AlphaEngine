import sys
import os
from unittest.mock import patch, MagicMock

# Force backend as current dir
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import main

def test_unbound_fix():
    # Mock a match in fallback state
    # This will trigger the fallback protection logic which uses best_odds
    with patch('main.get_live_stats') as mock_stats, \
         patch('main.fetch_league_standings') as mock_standings:
        
        mock_stats.return_value = {
            "is_fallback": True, "fallback_reason": "API_LIMIT",
            "goals_scored": 1.3, "goals_conceded": 1.3, "form": 0.5
        }
        mock_standings.return_value = []
        
        fixture = {
            "fixture": {"id": 1001, "date": "2026-03-18T20:00:00Z"},
            "teams": {"home": {"id": 1, "name": "Team A"}, "away": {"id": 2, "name": "Team B"}},
            "league": {"id": 39, "name": "PL", "country": "EN"},
            "_best_odds": {"home_win": 1.5, "draw": 4.0, "away_win": 6.5}
        }
        
        print("Running run_standard_analysis (should no longer crash)...")
        try:
            result = main.run_standard_analysis(fixture)
            print(f"Result is_fallback: {result.get('is_fallback')}")
            print(f"Probabilities (Home Win): {result.get('proba', {}).get('home_win')}")
            print("✅ SUCCESS: No UnboundLocalError!")
        except Exception as e:
            print(f"❌ FAILURE: Still crashing with {type(e).__name__}: {e}")
            sys.exit(1)

if __name__ == "__main__":
    test_unbound_fix()

