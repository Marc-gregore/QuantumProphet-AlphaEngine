
import requests
import os
from dotenv import load_dotenv

load_dotenv()
k = os.getenv("API_FOOTBALL_KEYS", "2996066b21b49f259734fba1fe57d862").split(",")[0].strip()
headers = {'x-apisports-key': k}
url = "https://v3.football.api-sports.io/fixtures?id=1528321"

try:
    res = requests.get(url, headers=headers)
    data = res.json()
    league = data['response'][0]['league']
    print(f"LEAGUE_ID: {league['id']} | NAME: {league['name']}")
except Exception as e:
    print(f"Error: {e}")

