import sqlite3
import json
import os

DB_PATH = './valuebet_cache.db'
STEAMERS_PATH = './steamers_db.json'

def check_keys():
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT response_json FROM api_cache WHERE url LIKE '%the-odds-api.com%'")
        
        all_db_ids = set()
        for (res_json,) in c.fetchall():
            try:
                data = json.loads(res_json)
                if isinstance(data, list):
                    for match in data:
                        if 'id' in match:
                            all_db_ids.add(match['id'])
            except:
                continue
        conn.close()
        
        with open(STEAMERS_PATH, "r", encoding="utf-8") as f:
            steamers = json.load(f)
        steamer_keys = set(steamers.keys())
        
        print(f"DB Odds IDs count: {len(all_db_ids)}")
        print(f"Steamer keys count: {len(steamer_keys)}")
        
        common = all_db_ids.intersection(steamer_keys)
        print(f"Common IDs found: {len(common)}")
        
        if len(common) > 0:
            print(f"Example common ID: {list(common)[0]}")
        else:
            print("No common IDs. Searching for partial matches...")
            # Check if any ID is a substring of another?
            for db_id in list(all_db_ids)[:10]:
                for s_key in list(steamer_keys)[:10]:
                    if db_id in s_key or s_key in db_id:
                        print(f"PARTIAL MATCH: {db_id} vs {s_key}")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_keys()

