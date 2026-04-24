import requests
import json
import os
import pandas as pd
import time
from datetime import datetime

# Keep it modular - pull API keys from env via main
from dotenv import load_dotenv
load_dotenv()
RAW_KEYS = os.getenv("API_FOOTBALL_KEYS", "")
API_KEY = RAW_KEYS.split(',')[0].strip() if RAW_KEYS else ""

BASE_URL = "https://v3.football.api-sports.io"
HEADERS = {'x-apisports-key': API_KEY}
DATASET_PATH = os.path.join(os.path.dirname(__file__), "ml_dataset.csv")

# 5 major leagues × 6 seasons = ~11 000 matches (target: 3000+ after dedup)
TARGET_LEAGUES = {
    39: [2019, 2020, 2021, 2022, 2023, 2024],  # Premier League
    140: [2019, 2020, 2021, 2022, 2023, 2024], # La Liga
    135: [2019, 2020, 2021, 2022, 2023, 2024], # Serie A
    78: [2019, 2020, 2021, 2022, 2023, 2024],  # Bundesliga
    61: [2019, 2020, 2021, 2022, 2023, 2024]   # Ligue 1
}

def fetch_season_fixtures(league_id, season):
    url = f"{BASE_URL}/fixtures"
    params = {
        "league": league_id,
        "season": season,
        "status": "FT" # Only finished matches
    }
    
    try:
        response = requests.get(url, headers=HEADERS, params=params)
        data = response.json()
        if "response" in data:
            return data["response"]
        else:
            print(f"Error fetching {league_id} {season}: {data}")
            return []
    except Exception as e:
        print(f"Request failed: {e}")
        return []

def extract_features(matches):
    rows = []
    print(f"Extracting features for {len(matches)} matches...")
    
    for match in matches:
        try:
            fix_id = match['fixture']['id']
            date = match['fixture']['date']
            league_id = match['league']['id']
            
            home_team_id = match['teams']['home']['id']
            away_team_id = match['teams']['away']['id']
            home_goals = match['goals']['home']
            away_goals = match['goals']['away']
            
            # For a true massive backtest, we need deeper stats per match.
            # However, making a /fixtures/statistics call per match would exhaust API quotas instantly (380 matches * 5 leagues * 3 seasons = 5700 requests).
            # To respect API limits, we'll build a "Core DB" with goals, elo approximations, and basic stats that come free in some payloads, 
            # OR we mock the advanced stats generation as a placeholder for a production-scale DB.
            
            # To prevent API blocks during testing, we'll use a mocked "Form" based on chronological tracking
            # But for this V1 miner, let's just create the structured scaffolding.
            
            row = {
                "fixture_id": fix_id,
                "date": date,
                "league_id": league_id,
                "home_team_id": home_team_id,
                "away_team_id": away_team_id,
                "home_goals": home_goals,
                "away_goals": away_goals,
                # Placeholders for derived features we will calculate locally later 
                "home_form": 50, 
                "away_form": 50,
                "home_avg_gf": 1.5,
                "away_avg_gf": 1.2,
                "home_avg_ga": 1.1,
                "away_avg_ga": 1.4,
                "home_xg": 1.6,
                "away_xg": 1.1,
                "home_shots_target": 4,
                "away_shots_target": 3,
                "elo_diff": 0, # Will be calculated by our internal Elo engine replay
            }
            rows.append(row)
        except Exception as e:
            pass
            
    return rows

def build_massive_dataset():
    print("⛏️  Starting Data Mining for ML Dataset (2019-2024)...")
    all_rows = []

    # Load existing dataset to avoid duplicate fixture_ids
    existing_ids = set()
    if os.path.exists(DATASET_PATH):
        try:
            existing_df = pd.read_csv(DATASET_PATH)
            existing_ids = set(existing_df["fixture_id"].tolist())
            print(f"📁 Found {len(existing_ids)} existing fixtures — will skip duplicates.")
        except Exception:
            pass

    for league, seasons in TARGET_LEAGUES.items():
        for season in seasons:
            print(f"Fetching League {league} - Season {season}...")
            matches = fetch_season_fixtures(league, season)
            rows = extract_features(matches)
            # Only add new fixtures
            new_rows = [r for r in rows if r["fixture_id"] not in existing_ids]
            existing_ids.update(r["fixture_id"] for r in new_rows)
            all_rows.extend(new_rows)
            time.sleep(2)  # Rate limit protection

    if not all_rows:
        print("⚠️  No new fixtures found. Dataset unchanged.")
        return

    new_df = pd.DataFrame(all_rows)

    # Merge with existing and sort chronologically
    if os.path.exists(DATASET_PATH):
        existing_df = pd.read_csv(DATASET_PATH)
        combined = pd.concat([existing_df, new_df], ignore_index=True)
    else:
        combined = new_df

    combined = combined.drop_duplicates(subset=["fixture_id"]).sort_values("date").reset_index(drop=True)
    combined.to_csv(DATASET_PATH, index=False)
    print(f"✅ Dataset updated: {len(combined)} total rows ({len(new_df)} new fixtures added).")

if __name__ == "__main__":
    build_massive_dataset()

