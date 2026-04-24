import requests
import os
from dotenv import load_dotenv

load_dotenv()
API_KEY = "d9dd87f2483861486fc588d85ec3a7f6"

def find_team():
    url = "https://v3.football.api-sports.io/teams"
    headers = {'x-apisports-key': API_KEY}
    params = {'search': 'Galatasaray'}
    r = requests.get(url, headers=headers, params=params)
    data = r.json()
    for t in data.get('response', []):
        print(f"Team: {t['team']['name']} (ID: {t['team']['id']}), Country: {t['team']['country']}")

def find_leagues():
    url = "https://v3.football.api-sports.io/fixtures"
    headers = {'x-apisports-key': API_KEY}
    # Let's check team 606 (Galatasaray)
    params = {'team': 606, 'last': 5}
    r = requests.get(url, headers=headers, params=params)
    data = r.json()
    for f in data.get('response', []):
        print(f"Match: {f['teams']['home']['name']} vs {f['teams']['away']['name']}, League: {f['league']['name']} (ID: {f['league']['id']})")

if __name__ == "__main__":
    print("--- Teams ---")
    find_team()
    print("--- Recent Matches for ID 606 ---")
    find_leagues()

