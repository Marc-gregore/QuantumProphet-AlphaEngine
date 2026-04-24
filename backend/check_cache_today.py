import sqlite3
import json
from datetime import datetime, timezone

def check_cache():
    conn = sqlite3.connect('valuebet_cache.db')
    cursor = conn.cursor()
    cursor.execute("SELECT fixture_id, result_json FROM analysis_cache")
    rows = cursor.fetchall()
    
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    print(f"Checking cache for date: {today}")
    print(f"Total cached matches: {len(rows)}")
    
    found_today = 0
    for fid, res_json in rows:
        data = json.loads(res_json)
        match_date = data.get("date", "")
        if match_date.startswith(today):
            found_today += 1
            print(f"Match {fid}: {data.get('home_team')} vs {data.get('away_team')} - Date: {match_date}")
            
    if found_today == 0:
        print("No matches for today found in cache.")
    else:
        print(f"Found {found_today} matches for today in cache.")

if __name__ == "__main__":
    check_cache()
