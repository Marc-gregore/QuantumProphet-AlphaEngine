import sqlite3
import json
import hashlib
import os

DB_PATH = './valuebet_cache.db'
MAP_FILE = './steamer_mapping.json'

def build_mapping():
    print("🛠️ BUILDING STEAMER MAPPING...")
    if not os.path.exists(DB_PATH):
        print("❌ DB NOT FOUND")
        return

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT response_json FROM api_cache WHERE url LIKE '%the-odds-api.com%'")
    
    mapping = {}
    row_count = 0
    match_count = 0
    
    for (res_json,) in c.fetchall():
        row_count += 1
        try:
            data = json.loads(res_json)
            if not isinstance(data, list): continue
            
            for match in data:
                odds_id = match.get('id')
                h_name = match.get('home_team')
                a_name = match.get('away_team')
                commence = match.get('commence_time')
                
                if odds_id and h_name and a_name:
                    # Use the native Odds API ID directly as the key
                    mapping[odds_id] = {
                        "h": h_name,
                        "a": a_name,
                        "date": commence[:10] if commence else None
                    }
                    match_count += 1
        except:
            continue
            
    conn.close()
    
    with open(MAP_FILE, "w", encoding="utf-8") as f:
        json.dump(mapping, f, indent=4)
        
    print(f"✅ Processed {row_count} cache rows.")
    print(f"✅ Created mapping for {len(mapping)} unique hashes.")
    print(f"📁 Saved to {MAP_FILE}")

if __name__ == "__main__":
    build_mapping()

