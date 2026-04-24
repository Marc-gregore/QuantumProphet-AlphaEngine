import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

def check_keys():
    keys_env = os.getenv("API_FOOTBALL_KEYS", "")
    keys = [k.strip() for k in keys_env.split(",") if k.strip()]
    
    for key in keys:
        print(f"\n--- Testing Key: {key[:6]}*** ---")
        url = "https://v3.football.api-sports.io/status"
        try:
            r = requests.get(url, headers={'x-apisports-key': key})
            print(f"Status: {r.status_code}")
            print(json.dumps(r.json(), indent=2))
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    check_keys()

