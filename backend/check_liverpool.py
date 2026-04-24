
import requests
import os
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()
API_KEYS_ENV = os.getenv("API_FOOTBALL_KEYS", "d9dd87f2483861486fc588d85ec3a7f6")
API_KEY = API_KEYS_ENV.split(",")[0].strip()

today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
url = f"https://v3.football.api-sports.io/fixtures?date={today}"
headers = {'x-apisports-key': API_KEY}

with open("liverpool_check_result.txt", "w", encoding="utf-8") as out:
    try:
        res = requests.get(url, headers=headers)
        data = res.json()
        fixtures = data.get('response', [])
        out.write(f"Found {len(fixtures)} fixtures today.\n")
        
        found = False
        for f in fixtures:
            h = f['teams']['home']['name']
            a = f['teams']['away']['name']
            time = f['fixture']['date']
            if 'Liverpool' in h or 'Liverpool' in a:
                out.write(f"MATCH FOUND: {h} vs {a} at {time} UTC\n")
                out.write(f"Fixture ID: {f['fixture']['id']}\n")
                out.write(f"Status: {f['fixture']['status']['long']}\n")
                found = True
                
        if not found:
            out.write("Liverpool match not found in today's fixtures.\n")
    except Exception as e:
        out.write(f"Error: {e}\n")

