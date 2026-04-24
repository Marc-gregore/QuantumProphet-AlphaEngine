"""
Enrich Dataset with Real Historical Odds
=========================================
This script reads the existing ml_dataset.csv, fetches real pre-match odds
from the API-Football /odds endpoint for each fixture_id, and writes
odds_home, odds_draw, odds_away columns back into the CSV.

Run once to backfill. Then re-run the backtest to see real equity curves.
"""

import requests
import pandas as pd
import os
import time
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://v3.football.api-sports.io"
RAW_KEYS = os.getenv("API_FOOTBALL_KEYS", "")
API_KEY = RAW_KEYS.split(',')[0].strip() if RAW_KEYS else ""
HEADERS = {'x-apisports-key': API_KEY}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(BASE_DIR, "ml_dataset.csv")

# Bookmaker IDs to consider (1=Bet365, 6=Bwin, 8=888sport, etc.)
PREFERRED_BOOKMAKERS = [1, 6, 8, 11]

def fetch_odds_for_fixture(fixture_id: int) -> dict:
    """
    Fetches pre-match 1X2 odds for a given fixture from the API.
    Returns a dict with keys: odds_home, odds_draw, odds_away
    """
    try:
        url = f"{BASE_URL}/odds"
        params = {
            "fixture": fixture_id,
            "bet": 1  # Bet ID 1 = Match Winner (1X2)
        }
        resp = requests.get(url, headers=HEADERS, params=params, timeout=10)
        data = resp.json()
        
        if not data.get("response"):
            return {}
        
        # Search for a preferred bookmaker
        for bookmaker_data in data["response"]:
            bookmakers = bookmaker_data.get("bookmakers", [])
            for bm in bookmakers:
                if bm.get("id") in PREFERRED_BOOKMAKERS:
                    for bet in bm.get("bets", []):
                        if bet.get("id") == 1:  # Match Winner
                            values = {v["value"]: float(v["odd"]) for v in bet.get("values", [])}
                            if "Home" in values and "Draw" in values and "Away" in values:
                                return {
                                    "odds_home": values["Home"],
                                    "odds_draw": values["Draw"],
                                    "odds_away": values["Away"]
                                }
        
        # Fallback: take first available bookmaker
        for bookmaker_data in data["response"]:
            bookmakers = bookmaker_data.get("bookmakers", [])
            for bm in bookmakers:
                for bet in bm.get("bets", []):
                    if bet.get("id") == 1:
                        values = {v["value"]: float(v["odd"]) for v in bet.get("values", [])}
                        if "Home" in values and "Draw" in values and "Away" in values:
                            return {
                                "odds_home": values["Home"],
                                "odds_draw": values["Draw"],
                                "odds_away": values["Away"]
                            }
    except Exception as e:
        print(f"  ⚠️  Error fetching odds for fixture {fixture_id}: {e}")
    
    return {}


def enrich_dataset():
    print("📊 Loading dataset...")
    if not os.path.exists(DATASET_PATH):
        print(f"❌ Dataset not found at {DATASET_PATH}")
        return
    
    df = pd.read_csv(DATASET_PATH)
    total = len(df)
    print(f"📁 Loaded {total} rows.")
    
    # Add odds columns if not present
    if "odds_home" not in df.columns:
        df["odds_home"] = None
    if "odds_draw" not in df.columns:
        df["odds_draw"] = None
    if "odds_away" not in df.columns:
        df["odds_away"] = None
    
    # Only process rows where odds_home is still missing
    missing_mask = df["odds_home"].isna()
    missing_df = df[missing_mask]
    print(f"🔍 {len(missing_df)} rows need odds enrichment.")
    
    api_calls = 0
    enriched = 0
    failed = 0
    
    for idx, row in missing_df.iterrows():
        fixture_id = int(row["fixture_id"])
        
        print(f"  [{api_calls+1}/{len(missing_df)}] Fetching odds for fixture {fixture_id}...", end=" ")
        
        odds = fetch_odds_for_fixture(fixture_id)
        api_calls += 1
        
        if odds:
            df.at[idx, "odds_home"] = odds["odds_home"]
            df.at[idx, "odds_draw"] = odds["odds_draw"]
            df.at[idx, "odds_away"] = odds["odds_away"]
            print(f"✅ {odds['odds_home']:.2f} / {odds['odds_draw']:.2f} / {odds['odds_away']:.2f}")
            enriched += 1
        else:
            print("⚠️  No odds available, keeping synthetic fallback.")
            failed += 1
        
        # Save every 30 rows to avoid losing progress
        if api_calls % 30 == 0:
            df.to_csv(DATASET_PATH, index=False)
            print(f"  💾 Progress saved ({api_calls}/{len(missing_df)})...")
        
        # Rate limit: 30 requests per minute on free plan = 2 seconds minimum per request
        time.sleep(2.1)
    
    # Final save
    df.to_csv(DATASET_PATH, index=False)
    
    print("\n" + "="*50)
    print(f"✅ ENRICHMENT COMPLETE")
    print(f"   Enriched: {enriched}/{len(missing_df)} fixtures")
    print(f"   Failed/No data: {failed}")
    print(f"   Dataset saved to: {DATASET_PATH}")
    print("="*50)
    
    # Preview coverage
    filled = df["odds_home"].notna().sum()
    print(f"\n📈 Odds Coverage: {filled}/{total} rows ({filled/total*100:.1f}%)")


if __name__ == "__main__":
    enrich_dataset()

