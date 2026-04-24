
import requests
import os
from dotenv import load_dotenv

load_dotenv()
token = os.getenv("API_FOOTBALL_KEYS", "d9dd87f2483861486fc588d85ec3a7f6").split(",")[0].strip()

url = "https://v3.football.api-sports.io/fixtures?live=all"
headers = {'x-apisports-key': token}

try:
    res = requests.get(url, headers=headers)
    data = res.json()
    live_matches = data.get('response', [])
    print(f"FOUND {len(live_matches)} LIVE MATCHES")
    for f in live_matches[:5]:
        h = f['teams']['home']['name']
        a = f['teams']['away']['name']
        score = f"{f['goals']['home']}-{f['goals']['away']}"
        elapsed = f['fixture']['status']['elapsed']
        print(f"ID: {f['fixture']['id']} | {h} {score} {a} | {elapsed}'")
except Exception as e:
    print(f"Error: {e}")

