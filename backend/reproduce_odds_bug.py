import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from main import run_standard_analysis
import json

# Mock fixture with odds using "home" instead of "home_win"
# This mimics the REAL data from periodic_fetch_job
mock_fixture = {
    "fixture": {"id": 12345, "date": "2026-03-20T20:00:00Z"},
    "league": {"id": 39, "name": "Premier League", "country": "England"},
    "teams": {
        "home": {"id": 1, "name": "Man City"},
        "away": {"id": 2, "name": "Real Madrid"}
    },
    "goals": {"home": 0, "away": 0},
    "_best_odds": {
        "home": 2.1, 
        "draw": 3.4, 
        "away": 3.2,
        "Under 2.5": 2.25 # Real odd is 2.25
    }
}

print("--- Testing Odds Mapping in run_standard_analysis ---")
print(f"Input Odds: {mock_fixture['_best_odds']}")

result = run_standard_analysis(mock_fixture, mock_fixture["_best_odds"])

print(f"\nResulting Odds in result_data: {result['odds']}")
print(f"Recommended Total Odds: {result['recommended_total']['odd']}")

if result['recommended_total']['odd'] == 2.25:
    print("\n✅ SUCCESS: Real odd (2.25) was preserved!")
else:
    print(f"\n❌ FAILURE: Real odd (2.25) was LOST. Got: {result['recommended_total']['odd']}")

# Also check 1X2 mapping
print(f"\nCheck 1X2 mapping:")
print(f"Probabilities: {result['proba']}")
print(f"Mapped Odds: {result['odds']}")
if result['odds'].get('home_win') == 2.1:
    print("✅ SUCCESS: 'home' correctly mapped to 'home_win'")
else:
    print("❌ FAILURE: 'home' mapping failed")

