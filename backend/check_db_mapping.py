import sqlite3
import json
import os

DB_PATH = './valuebet_cache.db'

def check_db():
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        # Check team_stats
        c.execute("SELECT COUNT(*) FROM team_stats")
        print(f"Team Stats Count: {c.fetchone()[0]}")
        
        c.execute("SELECT team_id, stats_json FROM team_stats LIMIT 5")
        for tid, s_json in c.fetchall():
            try:
                data = json.loads(s_json)
                name = data.get("team", {}).get("name")
                print(f"TID: {tid} Name: {name}")
            except:
                print(f"TID: {tid} JSON Error")
        
        # Check fixtures_results
        c.execute("SELECT COUNT(*) FROM fixtures_results")
        print(f"Fixtures Results Count: {c.fetchone()[0]}")
        
        c.execute("SELECT home_id, away_id, match_date FROM fixtures_results LIMIT 5")
        for h, a, d in c.fetchall():
            print(f"Match: {h} vs {a} on {d}")
            
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_db()

