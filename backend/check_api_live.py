import requests
import json

def check_live_api():
    try:
        r = requests.get("http://localhost:8000/api/matches")
        if r.status_code != 200:
            print(f"Error: {r.status_code}")
            return
        
        matches = r.json()
        print(f"Total matches: {len(matches)}")
        
        for m in matches:
            fixture_id = m.get('fixture', {}).get('id')
            h_name = m.get('teams', {}).get('home', {}).get('name')
            a_name = m.get('teams', {}).get('away', {}).get('name')
            league_name = m.get('league', {}).get('name')
            league_id = m.get('league', {}).get('id')
            
            # Check if this match is already analyzed in the cache
            # We can't see the full analyzed_cache easily, but we can try to call the analyze endpoint
            print(f"Match: {h_name} vs {a_name} ({league_name}, ID: {league_id})")
            
            # Let's try to analyze one match from PL or Ligue 1
            if league_id in [39, 61]:
                print(f"--> TARGET MATCH FOUND: {fixture_id}")
                ar = requests.get(f"http://localhost:8000/api/analyze/{fixture_id}")
                if ar.status_code == 200:
                    analysis = ar.json()
                    h_stats = analysis.get('h_stats', {})
                    has_elite = "elite_xg_per_90" in h_stats
                    print(f"    Analysis Elite Stats: {'FOUND' if has_elite else 'MISSING'}")
                    if not has_elite:
                        print(f"    Home Stats: {h_stats}")
                    else:
                        print(f"    Elite xG: {h_stats.get('elite_xg_per_90')}")
                else:
                    print(f"    Analysis Error: {ar.status_code}")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_live_api()

