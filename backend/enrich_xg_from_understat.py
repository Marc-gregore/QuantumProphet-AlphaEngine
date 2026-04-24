"""
Understat Per-Match xG Enrichment
===================================
Scrapes per-match xG & xGA from Understat for each league/season
and enriches ml_dataset.csv with real xG values.

Understat supports:
  EPL (Premier League), La_liga (La Liga), Bundesliga, Serie_A, Ligue_1

Run once to enrich the dataset. Takes ~5-10 minutes.
Progress is saved every 50 rows — safe to interrupt and resume.
"""

import requests
import re
import json
import os
import time
import pandas as pd
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(BASE_DIR, "ml_dataset.csv")

# Understat league slugs mapped to API-Football league IDs
LEAGUE_MAP = {
    39:  ("EPL",         [2022, 2023, 2024]),
    140: ("La_liga",     [2022, 2023, 2024]),
    78:  ("Bundesliga",  [2022, 2023, 2024]),
    135: ("Serie_A",     [2022, 2023, 2024]),
    61:  ("Ligue_1",     [2022, 2023, 2024]),
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept-Language": "en-US,en;q=0.9"
}


def decode_understat_json(raw: str) -> dict:
    """Decode the JSON.parse('...') encoded strings used by Understat."""
    try:
        # Try direct JSON
        return json.loads(raw)
    except Exception:
        pass
    try:
        # Understat uses unicode_escape encoding
        decoded = raw.encode('utf-8').decode('unicode_escape')
        return json.loads(decoded)
    except Exception:
        try:
            decoded = bytes(raw, 'utf-8').decode('unicode_escape')
            return json.loads(decoded)
        except Exception as e:
            print(f"  ⚠️ Decode error: {e}")
            return {}


def fetch_league_matches(understat_slug: str, season: int) -> list:
    """
    Fetch all finished matches with xG for a given Understat league/season.
    Returns list of dicts: {date, home_team, away_team, xg_home, xg_away, h_goals, a_goals}
    """
    url = f"https://understat.com/league/{understat_slug}/{season}"
    print(f"     Fetching {understat_slug} {season} from Understat...", end=" ", flush=True)

    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        if resp.status_code != 200:
            print(f"HTTP {resp.status_code}")
            return []
    except Exception as e:
        print(f"Error: {e}")
        return []

    # Extract datesData JSON block
    match = re.search(r"var datesData\s*=\s*JSON\.parse\('(.+?)'\)", resp.text)
    if not match:
        print("No datesData found.")
        return []

    raw = match.group(1)
    data = decode_understat_json(raw)

    if not data:
        print("Empty data.")
        return []

    matches = []
    for m in data:
        try:
            if m.get("isResult") != True:
                continue  # Skip upcoming matches

            home_xg = float(m.get("xG", {}).get("h", 0) or 0)
            away_xg = float(m.get("xG", {}).get("a", 0) or 0)
            home_goals = int(m.get("goals", {}).get("h", 0) or 0)
            away_goals = int(m.get("goals", {}).get("a", 0) or 0)
            date_str = m.get("datetime", "")[:10]  # YYYY-MM-DD

            home_team = m.get("h", {}).get("title", "")
            away_team = m.get("a", {}).get("title", "")

            matches.append({
                "date": date_str,
                "home_team": home_team,
                "away_team": away_team,
                "xg_home": home_xg,
                "xg_away": away_xg,
                "h_goals": home_goals,
                "a_goals": away_goals,
            })
        except Exception:
            pass

    print(f"✅ {len(matches)} matches.")
    return matches


def normalize_date(date_str: str) -> str:
    """Ensure date is YYYY-MM-DD format."""
    try:
        for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
            try:
                return datetime.strptime(date_str[:19], fmt[:len(date_str[: 19])]).strftime("%Y-%m-%d")
            except Exception:
                pass
        return date_str[:10]
    except Exception:
        return date_str[:10]


def enrich_with_xg():
    print("📊 Loading ml_dataset.csv...")
    df = pd.read_csv(DATASET_PATH)
    total = len(df)
    print(f"📁 {total} rows loaded.")

    # Normalize dates
    df["date_norm"] = df["date"].apply(normalize_date)

    # Build lookup key: (date, home_goals, away_goals) → xG
    # We can't match by team name since API-Football names differ from Understat
    # So we use date + scoreline as a unique identifier
    xg_lookup = {}  # (date, h_goals, a_goals_str_key) → (xg_home, xg_away)

    # Fetch all Understat data
    for league_id, (slug, seasons) in LEAGUE_MAP.items():
        for season in seasons:
            matches = fetch_league_matches(slug, season)
            for m in matches:
                key = (m["date"], m["h_goals"], m["a_goals"])
                xg_lookup[key] = (m["xg_home"], m["xg_away"])
            time.sleep(1.5)

    print(f"\n🔍 Built xG lookup with {len(xg_lookup)} entries.")

    # Match dataset rows to Understat entries
    enriched = 0
    not_found = 0

    for idx, row in df.iterrows():
        # Already has real xG? Skip if values look real (not the 1.6/1.1 placeholder)
        curr_home_xg = float(row.get("home_xg", 0) or 0)
        curr_away_xg = float(row.get("away_xg", 0) or 0)
        # Detect placeholder values — if xg is exactly 1.6 or 1.1, it needs update
        if curr_home_xg not in (0, 1.6) and curr_away_xg not in (0, 1.1):
            continue

        date_k = row["date_norm"]
        h_goals = int(row["home_goals"])
        a_goals = int(row["away_goals"])

        key = (date_k, h_goals, a_goals)
        result = xg_lookup.get(key)

        if result:
            df.at[idx, "home_xg"] = result[0]
            df.at[idx, "away_xg"] = result[1]
            enriched += 1
        else:
            not_found += 1

        # Save progress every 50
        if (enriched + not_found) % 50 == 0:
            df.to_csv(DATASET_PATH, index=False)
            print(f"  💾 Progress: {enriched} enriched, {not_found} not found...")

    # Remove temp col and final save
    df.drop(columns=["date_norm"], inplace=True, errors="ignore")
    df.to_csv(DATASET_PATH, index=False)

    print(f"\n✅ ENRICHMENT COMPLETE")
    print(f"   ✓ Enriched: {enriched}/{total}")
    print(f"   ✗ Not matched: {not_found}")
    print(f"   📂 Dataset saved: {DATASET_PATH}")


if __name__ == "__main__":
    enrich_with_xg()

