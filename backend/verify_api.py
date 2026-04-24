import requests
import json

def verify_api():
    try:
        url = "http://localhost:8000/api/matches"
        r = requests.get(url, timeout=10)
        matches = r.json()
        print(f"Total matches: {len(matches)}")
        
        targets = ["Liverpool", "Galatasaray", "Bayern", "Atalanta", "Barcelona", "Newcastle"]
        for m in matches:
            h = m['home_team']
            a = m['away_team']
            match_str = f"{h} vs {a}"
            if any(t in match_str for t in targets):
                print(f"Match: {match_str}")
                print(f"  is_fallback: {m.get('is_fallback')}")
                print(f"  data_depth: {m.get('data_depth')}")
    except Exception as e:
        print(f"API Error: {e}")

if __name__ == "__main__":
    verify_api()

