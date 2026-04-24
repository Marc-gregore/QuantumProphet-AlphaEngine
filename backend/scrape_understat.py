import requests
import re
import json

def get_understat_stats():
    url = "https://understat.com/league/EPL/2024"
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get(url, headers=headers)
    if r.status_code != 200:
        return None
    
    # Understat stores data in script tags
    # Example: var teamsData = JSON.parse('\x7B\x2230\x22\x3A\x7B\x22id\x22\x3A\x2230...
    match = re.search(r"teamsData\s+=\s+JSON.parse\('(.+?)'\)", r.text)
    if not match:
        return None
    
    encoded_data = match.group(1)
    # Decode the hex-encoded string
    decoded_data = encoded_data.encode('utf-8').decode('unicode_escape')
    data = json.loads(decoded_data)
    
    # Process into standard format
    results = {}
    for team_id, team_info in data.items():
        name = team_info['title']
        history = team_info['history']
        
        # Calculate totals
        total_xg = sum(float(h['xG']) for h in history)
        total_xga = sum(float(h['xGA']) for h in history)
        total_games = len(history)
        
        results[name] = {
            "xg_per_90": round(total_xg / total_games, 2) if total_games > 0 else 0,
            "xga_per_90": round(total_xga / total_games, 2) if total_games > 0 else 0,
            "matches_played": total_games
        }
    return results

if __name__ == "__main__":
    stats = get_understat_stats()
    if stats:
        print(f"SUCCESS: Found {len(stats)} teams.")
        print(json.dumps(stats, indent=2))
    else:
        print("FAIL: Could not find data.")

