import sys
import os
import json

# Add current dir to path
sys.path.append(os.getcwd())

# Mock environment if needed
os.environ["ODDS_API_KEY"] = "MOCKED"

import main

# Find a match from DATA_STORE (if we can access it, or just mock one)
# Actually, let's try to fetch one from the live API first so we have a real one
import requests
res = requests.get("https://valuebet-backend.onrender.com/api/matches")
matches = res.json().get("matches", [])
if not matches:
    print("No matches found on live API")
    sys.exit(1)

target = matches[0]
# Reconstruct what fetch_data_job passes
fixture_m = {
    "fixture": {"id": target["id"], "date": target["date"]},
    "league": {"name": target["league"]},
    "teams": {"home": {"name": target["home_team"]}, "away": {"name": target["away_team"]}},
    "_best_odds": {} # Mock
}

print(f"Analyzing {target['home_team']} vs {target['away_team']}...")
try:
    # We call run_standard_analysis directly as it's the core
    res_data = main.run_standard_analysis(fixture_m, {})
    print("Analysis SUCCESS!")
    print(json.dumps(res_data, indent=2)[:500])
except Exception as e:
    print(f"Analysis FAILED: {e}")
    import traceback
    traceback.print_exc()
