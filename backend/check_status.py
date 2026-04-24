import requests

r = requests.get('http://localhost:8000/api/matches', timeout=10)
d = r.json()
status = d.get('status')
prog = d.get('progress', {})
matches = d.get('matches', [])
analyzed = sum(1 for m in matches if m.get('analyzed'))

print(f'STATUS: {status}')
print(f'Progress: {prog}')
print(f'Matchs: {len(matches)} total | {analyzed} analyses')

for m in matches[:3]:
    odds = m.get('odds', {})
    home = odds.get('home_win', 0)
    o25 = odds.get('over25', 0)
    u25 = odds.get('under25', 0)
    ht = m.get('home_team', '?')
    at = m.get('away_team', '?')
    print(f'{ht} vs {at} | home@{home} o25@{o25} u25@{u25}')

