import time, requests, json

print('Attente 30s pour laisser le backend analyser...')
time.sleep(30)

r = requests.get('http://localhost:8000/api/matches', timeout=15)
data = r.json()
matches = data.get('matches', [])
analyzed = [m for m in matches if m.get('analyzed')]

print(f'Total: {len(matches)} matchs | Analyses: {len(analyzed)}')

real_count = 0
zero_count = 0

for m in analyzed[:6]:
    odds = m.get('odds', {})
    home = odds.get('home_win', 0)
    o25 = odds.get('over25', 0)
    u25 = odds.get('under25', 0)
    real = home > 1.01
    
    if real:
        real_count += 1
    else:
        zero_count += 1
    
    print(f"{m['home_team']} vs {m['away_team']}")
    print(f"  @Home={home} | @Over2.5={o25} | @Under2.5={u25}")
    print(f"  COTES REELLES: {'OUI' if real else 'NON - @0.00 (protection active)'}")
    
    rec = m.get('recommended_total')
    if rec and rec.get('odd', 0) > 1.01:
        lbl = rec.get('label', '')
        odd = rec.get('odd', 0)
        edge = rec.get('edge', 0) * 100
        print(f"  RECOMMANDATION: {lbl} @{odd} edge={edge:.1f}%")
    elif rec:
        print(f"  RECOMMANDATION: bloquee (cote @0.00 = pas de marche reel)")
    print()

print(f"BILAN: {real_count} avec vraies cotes | {zero_count} sans cotes marche (proteges)")

