
import requests
import os
from dotenv import load_dotenv

load_dotenv()
k = os.getenv("API_FOOTBALL_KEYS").split(",")[0].strip()
headers = {'x-apisports-key': k}
url = "https://v3.football.api-sports.io/fixtures?id=1528321"

res = requests.get(url, headers=headers)
data = res.json()
league = data['response'][0]['league']
print(f"RESULT_LEAGUE_ID: {league['id']}")
print(f"RESULT_LEAGUE_NAME: {league['name']}")

