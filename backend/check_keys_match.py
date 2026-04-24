import sqlite3
import json
import os

DB_PATH = './valuebet_cache.db'
STEAMERS_PATH = './steamers_db.json'

def find_common_ids():
    with open(STEAMERS_PATH, "r") as f:
        steamers = json.load(f)
    steamer_keys = list(steamers.keys())
    print(f"Sample steamer key: {steamer_keys[1] if len(steamer_keys) > 1 else 'N/A'}")

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT response_json FROM api_cache WHERE url LIKE '%the-odds-api.com%' LIMIT 10")
    
    found_matches = 0
    for (res_json,) in c.fetchall():
        data = json.loads(res_json)
        if isinstance(data, list):
            for match in data:
                m_id = match.get('id')
                if m_id in steamer_keys:
                    print(f"MATCH FOUND! ID: {m_id}")
                    found_matches += 1
    
    conn.close()
    print(f"Total matches between DB and Steamer keys: {found_matches}")

if __name__ == "__main__":
    find_common_ids()

