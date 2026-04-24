import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

def debug_team_stats(team_id, team_name):
    key = os.getenv("API_FOOTBALL_KEYS", "").split(",")[0].strip()
    url = "https://v3.football.api-sports.io/fixtures"
    headers = {'x-apisports-key': key}
    
    # 1. Test last=20
    params = {'team': team_id, 'last': 20}
    print(f"🚀 Testing {team_name} (ID: {team_id}) with last=20...")
    r = requests.get(url, headers=headers, params=params)
    data = r.json()
    
    if data.get("errors"):
        print(f"❌ Error for {team_name}: {data['errors']}")
        return
        
    fixtures = data.get("response", [])
    print(f"✅ Found {len(fixtures)} fixtures.")
    
    if len(fixtures) > 0:
        f = fixtures[0]
        print(f"🔎 Sample Fixture: {f['fixture']['id']} - {f['teams']['home']['name']} vs {f['teams']['away']['name']}")

if __name__ == "__main__":
    debug_team_stats(157, "Bayern Munich")
    debug_team_stats(33, "Manchester United")
    debug_team_stats(40, "Liverpool") # ID for Liverpool is 40

