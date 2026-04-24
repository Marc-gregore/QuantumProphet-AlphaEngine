
import os
import requests
from dotenv import load_dotenv

load_dotenv()

# Check Odds API directly
ODDS_API_KEY = os.getenv("ODDS_API_KEY")
if not ODDS_API_KEY:
    # Try alternate name if different
    ODDS_API_KEY = os.getenv("THE_ODDS_API_KEY")

print(f"ODDS_API_KEY present: {bool(ODDS_API_KEY)}")

if ODDS_API_KEY:
    url = f"https://api.the-odds-api.com/v4/sports/soccer_epl/odds/?apiKey={ODDS_API_KEY}&regions=eu&markets=h2h,totals"
    res = requests.get(url)
    print(f"Odds API Status (EPL): {res.status_code}")
    if res.status_code == 200:
        data = res.json()
        print(f"Matches found in EPL: {len(data)}")
    else:
        print(f"Odds API Error: {res.text}")

# Check API-Sports Fallback Connectivity
API_FOOTBALL_KEY = os.getenv("API_FOOTBALL_KEYS").split(",")[0]
url_fs = f"https://v3.football.api-sports.io/fixtures?date=2026-03-18"
headers = {"x-apisports-key": API_FOOTBALL_KEY}
res_fs = requests.get(url_fs, headers=headers)
print(f"API-Sports Status: {res_fs.status_code}")
if res_fs.status_code == 200:
    data_fs = res_fs.json()
    print(f"Total API-Sports fixtures: {len(data_fs.get('response', []))}")

