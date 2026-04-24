import sqlite3
import json
import hashlib
import os

DB_PATH = './valuebet_cache.db'
STEAMERS_PATH = './steamers_db.json'

def brute_force_hash():
    with open(STEAMERS_PATH, "r") as f:
        steamers = json.load(f)
    steamer_keys = set(steamers.keys())
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT response_json FROM api_cache WHERE url LIKE '%the-odds-api.com%' LIMIT 20")
    
    for (res_json,) in c.fetchall():
        data = json.loads(res_json)
        if not isinstance(data, list): continue
        for match in data:
            h = match.get('home_team')
            a = match.get('away_team')
            id = match.get('id')
            t = match.get('commence_time', '')[:10]
            
            # Try combinations
            combos = [
                f"{h}_{a}_{t}",
                f"{h}_{a}",
                f"{id}_{h}_{a}",
                f"{h}{a}{t}",
                f"{h}-{a}-{t}",
                f"{h} vs {a}",
                id
            ]
            
            for s in combos:
                if not s: continue
                md5 = hashlib.md5(s.encode()).hexdigest()
                if md5 in steamer_keys:
                    print(f"FOUND MATCH! String: '{s}' -> Hash: {md5}")
                    return

    print("No combination matched.")
    conn.close()

if __name__ == "__main__":
    brute_force_hash()

