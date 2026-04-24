
import requests
import os
from dotenv import load_dotenv

load_dotenv()
k = os.getenv("API_FOOTBALL_KEYS").split(",")[0].strip()
headers = {'x-apisports-key': k}
url = "https://v3.football.api-sports.io/fixtures?id=1528321"

try:
    res = requests.get(url, headers=headers)
    data = res.json()
    league = data['response'][0]['league']
    with open("league_id_result.txt", "w", encoding="utf-8") as out:
        out.write(f"ID: {league['id']}\n")
        out.write(f"NAME: {league['name']}\n")
except Exception as e:
    with open("league_id_result.txt", "w", encoding="utf-8") as out:
        out.write(f"Error: {e}\n")

