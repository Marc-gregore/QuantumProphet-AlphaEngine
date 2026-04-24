import json
from datetime import datetime

with open('steamers_db.json') as f:
    db = json.load(f)

match = next((v for v in db.values() if 'Olympiacos' in v.get('home_team','') and 'Real' in v.get('away_team','')), None)

if not match:
    print("Match not found.")
else:
    print(f"=== Analysis: {match['home_team']} v {match['away_team']} ===")
    print(f"Sport: {match.get('sport_type')} ({match.get('sport_key')})")
    print(f"Kickoff: {match.get('commence_time')}")
    print(f"Sharp Action: {match.get('sharp_action')}")
    
    h2h = match.get('history', [])
    print(f"\n--- Odds History (Away Win) ---")
    for entry in h2h:
        t = entry.get('time')[:19]
        odds = entry.get('odds', {}).get('a', 0)
        print(f"  {t} | Odds: {odds}")
    
    curr_a = h2h[-1].get('odds', {}).get('a', 0) if h2h else 0
    open_a = match.get('open_away', 0)
    drop = ((open_a / curr_a) - 1) * 100 if curr_a > 0 else 0
    
    print(f"\nClosing Summary:")
    print(f"  Opening: {open_a}")
    print(f"  Current: {curr_a}")
    print(f"  Drop: {drop:.2f}%")
    
    # Simple Value/Kelly logic
    user_prob = 0.523 # From user request
    fair_odds = 1 / user_prob
    edge = (user_prob * curr_a) - 1
    print(f"  Fair Odds (User): {fair_odds:.2f}")
    print(f"  Edge: {edge*100:.1f}%")
