import json

with open('steamers_db.json') as f:
    db = json.load(f)

# All basketball items
bball = [(k, v) for k, v in db.items() if v.get('sport_type') == 'basketball']
print(f"Basketball matches in DB: {len(bball)}")

# Show some examples
for k, v in bball[:10]:
    h = v.get('home_team', '?')
    a = v.get('away_team', '?')
    sk = v.get('sport_key', '?')
    st = v.get('sport_type', '?')
    drop = max(v.get('drop_home',0), v.get('drop_away',0), v.get('drop_over25',0))
    print(f"  [{st}] {h} v {a} ({sk}) | Max Drop: {drop*100:.1f}%")

# Check if any basketball is sharp
sharp_bball = [v for k,v in bball if v.get('sharp_action')]
print(f"\nSharp Basketball signals: {len(sharp_bball)}")
for v in sharp_bball[:5]:
    print(f"  [SHARP] {v.get('home_team')} v {v.get('away_team')} | Drop: {max(v.get('drop_home',0), v.get('drop_away',0), v.get('drop_over25',0))*100:.1f}%")
