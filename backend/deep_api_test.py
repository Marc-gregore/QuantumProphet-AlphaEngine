import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

def deep_test():
    key = os.getenv("API_FOOTBALL_KEYS", "").split(",")[0].strip()
    url = "https://v3.football.api-sports.io/fixtures"
    headers = {'x-apisports-key': key}
    
    # Try last=20
    params = {'team': 33, 'last': 20}
    r = requests.get(url, headers=headers, params=params)
    data = r.json()
    
    print("--- RAW API RESPONSE (last=20) ---")
    print(json.dumps(data, indent=2))
    
    if data.get("errors"):
        print("\n❌ Errors detected!")
    else:
        print(f"\n✅ Success! Response size: {len(data.get('response', []))}")

if __name__ == "__main__":
    deep_test()

