
import os
import requests
from dotenv import load_dotenv
from datetime import datetime, timezone

load_dotenv()

API_KEY = os.getenv("API_FOOTBALL_KEYS").split(",")[0]
url = "https://v3.football.api-sports.io/fixtures?date=2026-03-18"
headers = {"x-apisports-key": API_KEY}

res = requests.get(url, headers=headers)
data = res.json()

if data.get("response"):
    print(f"Total fixtures for 2026-03-18: {len(data['response'])}")
    target_leagues = [2, 3, 848, 1, 4, 39, 140, 135, 78, 61, 94, 88, 144, 203, 253, 262, 71]
    for f in data['response']:
        l_id = f['league']['id']
        if l_id in target_leagues:
            print(f"Match: {f['teams']['home']['name']} vs {f['teams']['away']['name']} | League: {f['league']['name']} ({l_id}) | Status: {f['fixture']['status']['short']} | Time: {f['fixture']['date']}")
else:
    print("No response or error")

