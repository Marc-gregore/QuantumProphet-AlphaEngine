import json
from datetime import datetime, timezone

with open('steamers_db.json') as f:
    db = json.load(f)

now = datetime.now(timezone.utc)
items = sorted(db.items(), key=lambda x: x[1].get('timestamp',''), reverse=True)

print(f"=== STEAMERS_DB STATE | Now: {now.strftime('%Y-%m-%d %H:%M UTC')} ===")
print(f"Total entries: {len(db)}")
print("\n--- Top 10 Most Recent ---")
for k, v in items[:10]:
    h = v.get('home_team', '?')
    a = v.get('away_team', '?')
    ts = v.get('timestamp', '')[:19]
    kickoff = v.get('commence_time', 'N/A')[:16]
    sharp = v.get('sharp_action', False)
    hist_count = len(v.get('history', []))
    print(f"  {'[SHARP]' if sharp else '[     ]'} {h} v {a}")
    print(f"           Last Update: {ts} | Kickoff: {kickoff} | History Points: {hist_count}")

print("\n--- Future Matchs Only (Kickoff > Now) ---")
future = []
for k, v in db.items():
    ct = v.get('commence_time', '')
    if ct:
        try:
            cd = datetime.fromisoformat(ct.replace('Z', '+00:00'))
            if cd > now:
                future.append((k, v, cd))
        except:
            pass

future.sort(key=lambda x: x[2])
print(f"Total future matches tracked: {len(future)}")
for k, v, cd in future[:10]:
    h = v.get('home_team', '?')
    a = v.get('away_team', '?')
    sharp = v.get('sharp_action', False)
    drops = [v.get('drop_home',0), v.get('drop_away',0), v.get('drop_draw',0), v.get('drop_over25',0)]
    print(f"  {'[SHARP]' if sharp else '[     ]'} {h} v {a} | KO: {cd.strftime('%d/%m %H:%M')} | MaxDrop: {max(drops)*100:.1f}%")
