import json
from datetime import datetime

with open('steamers_db.json') as f:
    db = json.load(f)

# All sharp actions
sharp = [(k, v) for k, v in db.items() if v.get('sharp_action')]
print(f"Total sharp signals in DB: {len(sharp)}")

# Today's signals
today_str = '2026-04-05'
today = [(k, v) for k, v in sharp if today_str in v.get('timestamp', '')]
print(f"Sharp alerts today ({today_str}): {len(today)}")

for k, v in today[:10]:
    h = v.get('home_team', '?')
    a = v.get('away_team', '?')
    ts = v.get('timestamp', '')[:16]
    c = v.get('commence_time', 'N/A')[:16]
    drop = max(v.get('drop_home',0), v.get('drop_away',0), v.get('drop_draw',0), v.get('drop_over25',0))
    print(f"  {h} v {a} | Detected: {ts} | Kickoff: {c} | Drop: {drop*100:.1f}%")

# Also check sent alerts
print("\nChecking sent_sharp_alerts.json...")
try:
    with open('sent_sharp_alerts.json') as f:
        sent = json.load(f)
    print(f"Total sent alerts: {len(sent)}")
    today_sent = {k: v for k, v in sent.items() if today_str in str(v)}
    print(f"Sent today: {len(today_sent)}")
    for k, v in list(today_sent.items())[:5]:
        print(f"  {k}: {str(v)[:80]}")
except Exception as e:
    print(f"Error: {e}")
