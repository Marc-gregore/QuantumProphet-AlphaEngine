
import os
import sys
import json
import traceback

# Ensure backend path is included
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from main import analyze_single_match

fixture_id = "1528321" # Galatasaray vs Liverpool

print(f"Triggering DEEP analysis for Liverpool (Fixture {fixture_id})...")
try:
    result = analyze_single_match(fixture_id)
    print("\n--- ANALYSIS RESULT ---")
    if "error" in result:
        print(f"Error: {result['error']}")
    else:
        print(f"Match: {result['home_team']} vs {result['away_team']}")
        p = result['proba']
        print(f"Proba IA: Home {p['home_win']:.1%}, Draw {p['draw']:.1%}, Away {p['away_win']:.1%}")
        o = result['odds']
        print(f"Market Odds: Home {o['home_win']}, Draw {o['draw']}, Away {o['away_win']}")
        
        # Calculate edges
        e_h = (p['home_win'] * o['home_win']) - 1
        e_d = (p['draw'] * o['draw']) - 1
        e_a = (p['away_win'] * o['away_win']) - 1
        print(f"Edges: Home {e_h:.2%}, Draw {e_d:.2%}, Away {e_a:.2%}")
        
except Exception as e:
    traceback.print_exc()

