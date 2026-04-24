import os
import requests
from dotenv import load_dotenv

load_dotenv()

def check_keys():
    keys_env = os.getenv("API_FOOTBALL_KEYS", "")
    keys = [k.strip() for k in keys_env.split(",") if k.strip()]
    
    if not keys:
        print("❌ No API keys found in .env")
        return

    print(f"🔍 Testing {len(keys)} keys...")
    
    for i, key in enumerate(keys):
        print(f"\n--- Key {i+1}: {key[:6]}*** ---")
        url = "https://v3.football.api-sports.io/status"
        headers = {'x-apisports-key': key}
        
        try:
            r = requests.get(url, headers=headers, timeout=10)
            if r.status_code == 200:
                data = r.json()
                response = data.get("response", {})
                if not response:
                    print(f"❌ Empty response from /status: {data}")
                    continue
                    
                account = response.get("account", {}) or {}
                subscription = response.get("subscription", {}) or {}
                requests_data = response.get("requests", {}) or {}
                
                print(f"✅ Status: Valid")
                print(f"👤 Name: {account.get('firstname', 'N/A')} {account.get('lastname', 'N/A')}")
                print(f"📦 Plan: {subscription.get('plan', 'N/A')}")
                print(f"📊 Requests Today: {requests_data.get('current', 'N/A')}/{requests_data.get('limit_day', 'N/A')}")
                
                # Test 'last=3' support
                print("🧪 Testing 'last=3' support...")
                test_url = "https://v3.football.api-sports.io/fixtures"
                test_params = {'team': 33, 'last': 3} # Manchester United
                r_test = requests.get(test_url, headers=headers, params=test_params, timeout=10)
                test_data = r_test.json()
                
                if test_data.get("errors"):
                    print(f"❌ 'last' parameter error: {test_data['errors']}")
                else:
                    print(f"✅ 'last' parameter supported! ({len(test_data.get('response', []))} fixtures found)")
            else:
                print(f"❌ Error {r.status_code}: {r.text}")
        except Exception as e:
            print(f"❌ Request failed: {e}")

if __name__ == "__main__":
    check_keys()

