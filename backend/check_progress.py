
import requests
import json

try:
    res = requests.get("http://localhost:8000/api/matches", timeout=15)
    if res.status_code == 200:
        data = res.json()
        print(f"Status: {data.get('status')}")
        print(f"Is Loading: {data.get('is_loading')}")
        print(f"Matches count: {len(data.get('matches', []))}")
        print(f"Progress: {data.get('progress')}")
except Exception as e:
    print(f"Error: {e}")

