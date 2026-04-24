import requests
import json

keys = [
    'bc942c89c72dc542681fd88996ca207f', 
    '7d5986595c317ec91c9682e29e85f972'
]

endpoints = {
    "Football": "https://v3.football.api-sports.io/status",
    "Basketball": "https://v1.basketball.api-sports.io/status",
    "Baseball": "https://v1.baseball.api-sports.io/status"
}

for k in keys:
    print(f"--- Testing Key: {k[:10]}... ---")
    for name, url in endpoints.items():
        try:
            r = requests.get(url, headers={'x-apisports-key': k}, timeout=10).json()
            errors = r.get('errors')
            status = "WORKING ✅" if not errors else f"BLOCKED ❌ ({errors})"
            print(f"  {name}: {status}")
        except Exception as e:
            print(f"  {name}: ERROR ({str(e)})")

