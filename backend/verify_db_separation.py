import json
from datetime import datetime

with open('steamers_db.json') as f:
    db = json.load(f)

football = [v for v in db.values() if v.get('sport_type') == 'football']
basketball = [v for v in db.values() if v.get('sport_type') == 'basketball']
others = [v for v in db.values() if v.get('sport_type') not in ['football', 'basketball']]

print(f"=== STEAMERS_DB Audit ===")
print(f"Total entries: {len(db)}")
print(f"Football (⚽): {len(football)}")
print(f"Basketball (🏀): {len(basketball)}")
print(f"Others: {len(others)}")

if football:
    last_fb = max(football, key=lambda x: x.get('timestamp', ''))
    print(f"Latest Football Signal: {last_fb.get('home_team')} v {last_fb.get('away_team')} @ {last_fb.get('timestamp')}")

if basketball:
    last_bb = max(basketball, key=lambda x: x.get('timestamp', ''))
    print(f"Latest Basketball Signal: {last_bb.get('home_team')} v {last_bb.get('away_team')} @ {last_bb.get('timestamp')}")

# Verify no overlap in IDs or corrupted matches
for k, v in db.items():
    if not v.get('home_team') or not v.get('away_team'):
        print(f"WARNING: Potential corruption in ID {k}")
