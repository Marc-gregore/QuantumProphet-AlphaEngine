import json
from datetime import datetime

with open('steamers_db.json') as f:
    db = json.load(f)

# All LDC items
ldc = [(k, v) for k, v in db.items() if 'champs_league' in str(v.get('sport_key', ''))]
print(f"LDC matches in DB: {len(ldc)}")

# Show matches with drops > 1%
significant = []
for k, v in ldc:
    h = v.get('home_team', '?')
    a = v.get('away_team', '?')
    kickoff = v.get('commence_time', 'N/A')[:16]
    ts = v.get('timestamp', '')[:19]
    drop = max(v.get('drop_home',0), v.get('drop_away',0), v.get('drop_over25',0))
    if drop > 0.01:
        significant.append((h, a, kickoff, ts, drop))

print(f"\n--- Matches with drops > 1.0% ---")
for h, a, ko, ts, d in sorted(significant, key=lambda x: x[4], reverse=True):
    print(f"  {h} v {a} | KO: {ko} | Drop: {d*100:.2f}% | Detected: {ts}")

# Also show all matches tracked
if not significant:
    print("None yet. All LDC matches at 0.0% drop (Opening odds just seen).")
    for k, v in ldc[:5]:
        print(f"  Tracked: {v.get('home_team')} v {v.get('away_team')} | KO: {v.get('commence_time','N/A')[:16]}")
