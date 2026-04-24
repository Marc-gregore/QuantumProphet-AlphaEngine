
import os
import sys
import json
from datetime import datetime, timezone

# Ensure backend path is included
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from main import get_live_stats, safe_request, get_api_football_headers
from ai_tools import live_engine, match_narrative
import telegram_alerts

fixture_id = 1528321
url = f"https://v3.football.api-sports.io/fixtures?id={fixture_id}"
headers = get_api_football_headers()

res = safe_request(url, headers=headers)
fixture = res['response'][0]

h_id = fixture['teams']['home']['id']
a_id = fixture['teams']['away']['id']
h_name = fixture['teams']['home']['name']
a_name = fixture['teams']['away']['name']

h_stats = get_live_stats(h_id, fixture['league']['id'], h_name, fixture['fixture']['date'])
a_stats = get_live_stats(a_id, fixture['league']['id'], a_name, fixture['fixture']['date'])

# Monte Carlo
mc_results = live_engine.simulate_minute_by_minute(h_stats, a_stats, num_simulations=10000)

p = mc_results['1x2']
p_home, p_draw, p_away = p['home'], p['draw'], p['away']

# Real Market Odds (found earlier: 4.33, 3.75, 1.75)
best_odds = {"Home": 4.33, "Draw": 3.75, "Away": 1.75}

# Determine Pick
e_home = (p_home * 4.33) - 1
e_draw = (p_draw * 3.75) - 1
e_away = (p_away * 1.75) - 1

# Prepare for notification
target_pick = ""
target_edge = 0
target_kelly = 0

if e_away > 0.04 and p_away > 0.50:
    target_pick = "AWAY"
    target_edge = e_away
elif e_home > 0.04 and p_home > 0.40:
    target_pick = "HOME"
    target_edge = e_home
elif e_draw > 0.04 and p_draw > 0.30:
    target_pick = "DRAW"
    target_edge = e_draw

if target_pick:
    print(f"ALERTE DETECTÉE: {target_pick} with {target_edge:.1%} Edge.")
    # Format proxy for alert
    telegram_proxy_data = {
        'teams': {'home': {'name': h_name}, 'away': {'name': a_name}},
        'fixture': {'date': fixture['fixture']['date']},
        '_best_odds': best_odds
    }
    
    # Send alert
    telegram_alerts.notify_valuebet_async(
        telegram_proxy_data,
        {"home_win": p_home, "draw": p_draw, "away_win": p_away},
        target_edge,
        0.02, # Kelly test
        target_pick,
        mc_results,
        "classic",
        ai_thoughts=["Force sync manual trigger for user"],
        is_final=True
    )
    print("Alert sent to Telegram!")
else:
    print("No strong value found for Liverpool match.")
    print(f"IA Probas: H {p_home:.1%}, D {p_draw:.1%}, A {p_away:.1%}")

