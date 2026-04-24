import os
import json
import pandas as pd
from datetime import datetime

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(BASE_DIR, "ml_dataset.csv")
STEAMERS_PATH = os.path.join(BASE_DIR, "steamers_db.json")
MAPPING_PATH = os.path.join(BASE_DIR, "steamer_mapping.json")
OUTPUT_PATH = os.path.join(BASE_DIR, "ml_market_aware_dataset.csv")

def calc_drop(opened, curr):
    """Corrected formula: (opened / curr) - 1. Measures probability increase."""
    if not opened or not curr or curr == 0: return 0
    return (float(opened) / float(curr)) - 1

def enrich():
    print("🚀 Starting Dataset Enrichment with Market Sentiment...")
    
    # 1. Load Data
    if not os.path.exists(DATASET_PATH): 
        print(f"❌ Missing {DATASET_PATH}"); return
    
    df = pd.read_csv(DATASET_PATH)
    print(f"✅ Loaded {len(df):,} matches.")

    if not os.path.exists(STEAMERS_PATH) or not os.path.exists(MAPPING_PATH):
        print("⚠️ Missing market data. Generating empty columns.")
        df['drop_home'] = 0.0
        df['drop_away'] = 0.0
        df.to_csv(OUTPUT_PATH, index=False)
        return

    with open(STEAMERS_PATH, "r", encoding="utf-8") as f:
        steamers = json.load(f)
    
    with open(MAPPING_PATH, "r", encoding="utf-8") as f:
        mapping = json.load(f)
    
    # Pre-process mapping to facilitate reverse lookups (Team H/A/Date -> Hash)
    lookup = {}
    for f_hash, info in mapping.items():
        key = (info['h'].lower(), info['a'].lower(), info['date'][:10])
        lookup[key] = f_hash

    # 2. Iterate and Match
    drop_h_list = []
    drop_a_list = []
    match_count = 0

    for idx, row in df.iterrows():
        h = str(row.get('home_team', '')).lower()
        a = str(row.get('away_team', '')).lower()
        d = str(row.get('date', ''))[:10]
        
        key = (h, a, d)
        f_hash = lookup.get(key)
        
        dh, da = 0.0, 0.0
        
        if f_hash and f_hash in steamers:
            match_count += 1
            s_info = steamers[f_hash]
            
            # Opening Odds
            oh = s_info.get("open_home")
            oa = s_info.get("open_away")
            
            # Current Odds (Latest from history)
            history = s_info.get("history", [])
            if history:
                latest_odds = history[-1].get("odds", {})
                ch = latest_odds.get("h")
                ca = latest_odds.get("a")
                
                dh = calc_drop(oh, ch)
                da = calc_drop(oa, ca)
        
        drop_h_list.append(dh)
        drop_a_list.append(da)

    # 3. Add Columns and Save
    df['drop_home'] = drop_h_list
    df['drop_away'] = drop_a_list
    
    df.to_csv(OUTPUT_PATH, index=False)
    
    print(f"✨ Enrichment Complete!")
    print(f"📊 Total Matches matched: {match_count}")
    print(f"📁 Output saved to: {OUTPUT_PATH}")
    
    # Statistics
    non_zero = df[(df['drop_home'] != 0) | (df['drop_away'] != 0)]
    print(f"📈 Records with market data: {len(non_zero)}")

if __name__ == "__main__":
    enrich()

