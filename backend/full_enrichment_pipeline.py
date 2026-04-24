"""
Full Enrichment Pipeline — Phase 5
=====================================
Runs all enrichment steps in sequence:
  1. xG from Understat (2019-2024)
  2. Rolling features (form, avg GF/GA, H2H, rest days)
  3. Poisson calibrated odds (7% vig)

Run this ONCE after data_miner.py to get a fully enriched dataset.
"""

import pandas as pd
import numpy as np
import os
import re
import json
import time
import requests
from datetime import datetime
from scipy.stats import poisson

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(BASE_DIR, "ml_dataset.csv")
BOOKIE_MARGIN = 0.07
FORM_WINDOW = 5
ROLLING_WINDOW = 10

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept-Language": "en-US,en;q=0.9"
}

LEAGUE_MAP = {
    39:  ("EPL",         [2019, 2020, 2021, 2022, 2023, 2024]),
    140: ("La_liga",     [2019, 2020, 2021, 2022, 2023, 2024]),
    78:  ("Bundesliga",  [2019, 2020, 2021, 2022, 2023, 2024]),
    135: ("Serie_A",     [2019, 2020, 2021, 2022, 2023, 2024]),
    61:  ("Ligue_1",     [2019, 2020, 2021, 2022, 2023, 2024]),
}


# ─────────────────────────────────────────────
# STEP 1 — Understat xG enrichment
# ─────────────────────────────────────────────

def decode_understat_json(raw):
    try:
        return json.loads(raw)
    except Exception:
        pass
    try:
        return json.loads(raw.encode("utf-8").decode("unicode_escape"))
    except Exception:
        return {}


def fetch_league_matches_understat(slug, season):
    url = f"https://understat.com/league/{slug}/{season}"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        if resp.status_code != 200:
            return []
    except Exception:
        return []

    match = re.search(r"var datesData\s*=\s*JSON\.parse\('(.+?)'\)", resp.text)
    if not match:
        return []

    data = decode_understat_json(match.group(1))
    matches = []
    for m in data:
        try:
            if not m.get("isResult"):
                continue
            xg_h = float(m.get("xG", {}).get("h", 0) or 0)
            xg_a = float(m.get("xG", {}).get("a", 0) or 0)
            h_goals = int(m.get("goals", {}).get("h", 0) or 0)
            a_goals = int(m.get("goals", {}).get("a", 0) or 0)
            date_str = m.get("datetime", "")[:10]
            matches.append({
                "date": date_str,
                "h_goals": h_goals,
                "a_goals": a_goals,
                "xg_home": xg_h,
                "xg_away": xg_a,
            })
        except Exception:
            pass
    return matches


def enrich_xg(df):
    print("\n📡 STEP 1: Understat xG enrichment...")
    xg_lookup = {}
    for league_id, (slug, seasons) in LEAGUE_MAP.items():
        for season in seasons:
            print(f"   Fetching {slug} {season}...", end=" ", flush=True)
            matches = fetch_league_matches_understat(slug, season)
            for m in matches:
                key = (m["date"], m["h_goals"], m["a_goals"])
                xg_lookup[key] = (m["xg_home"], m["xg_away"])
            print(f"✅ {len(matches)} matches")
            time.sleep(1.5)

    print(f"   Lookup has {len(xg_lookup)} entries. Matching to dataset...")

    df["date_norm"] = df["date"].apply(lambda x: str(x)[:10])
    enriched = 0

    for idx, row in df.iterrows():
        curr_home = float(row.get("home_xg", 0) or 0)
        curr_away = float(row.get("away_xg", 0) or 0)
        if curr_home not in (0, 1.6) and curr_away not in (0, 1.1):
            continue  # Already has real xG
        key = (row["date_norm"], int(row["home_goals"]), int(row["away_goals"]))
        result = xg_lookup.get(key)
        if result:
            df.at[idx, "home_xg"] = result[0]
            df.at[idx, "away_xg"] = result[1]
            enriched += 1

    df.drop(columns=["date_norm"], inplace=True, errors="ignore")
    coverage = df[df["home_xg"] != 1.6].shape[0]
    print(f"   Enriched {enriched} new rows. Real xG coverage: {coverage}/{len(df)} ({coverage/len(df)*100:.1f}%)")
    return df


# ─────────────────────────────────────────────
# STEP 2 — Rolling features
# ─────────────────────────────────────────────

def compute_rolling(df):
    print("\n📊 STEP 2: Rolling features computation...")

    df["date_parsed"] = pd.to_datetime(df["date"], utc=True, errors="coerce")
    df = df.sort_values("date_parsed").reset_index(drop=True)

    for col, default in [("home_form", 50.0), ("away_form", 50.0),
                          ("home_avg_gf", 0.0), ("away_avg_gf", 0.0),
                          ("home_avg_ga", 0.0), ("away_avg_ga", 0.0),
                          ("h2h_edge", 0.0), ("rest_days_home", 7.0), ("rest_days_away", 7.0)]:
        df[col] = default

    team_history = {}
    h2h_history = {}

    for idx, row in df.iterrows():
        h_id = int(row["home_team_id"])
        a_id = int(row["away_team_id"])
        h_goals = int(row["home_goals"])
        a_goals = int(row["away_goals"])
        date = row["date_parsed"]

        def get_form(tid, n=FORM_WINDOW):
            hist = team_history.get(tid, [])
            recent = hist[-n:]
            if not recent:
                return 50.0
            return round(sum(1 for r in recent if r["result"] == "W") / len(recent) * 100, 1)

        def get_avg(tid, key, n=ROLLING_WINDOW):
            hist = team_history.get(tid, [])
            recent = hist[-n:]
            if not recent:
                return 1.5 if key == "gf" else 1.1
            return round(float(np.mean([r[key] for r in recent])), 2)

        def get_rest(tid):
            hist = team_history.get(tid, [])
            if not hist or pd.isna(date):
                return 7.0
            last = hist[-1]["date"]
            if pd.isna(last):
                return 7.0
            return float(min((date - last).days, 30))

        df.at[idx, "home_form"] = get_form(h_id)
        df.at[idx, "away_form"] = get_form(a_id)
        df.at[idx, "home_avg_gf"] = get_avg(h_id, "gf")
        df.at[idx, "home_avg_ga"] = get_avg(h_id, "ga")
        df.at[idx, "away_avg_gf"] = get_avg(a_id, "gf")
        df.at[idx, "away_avg_ga"] = get_avg(a_id, "ga")
        df.at[idx, "rest_days_home"] = get_rest(h_id)
        df.at[idx, "rest_days_away"] = get_rest(a_id)

        h2h_key = (h_id, a_id)
        h2h = h2h_history.get(h2h_key, [])
        df.at[idx, "h2h_edge"] = float(h2h.count("H") - h2h.count("A"))

        # Update histories
        if h_goals > a_goals:
            h_res, a_res, h2h_out = "W", "L", "H"
        elif h_goals < a_goals:
            h_res, a_res, h2h_out = "L", "W", "A"
        else:
            h_res, a_res, h2h_out = "D", "D", "D"

        team_history.setdefault(h_id, []).append({"date": date, "gf": h_goals, "ga": a_goals, "result": h_res})
        team_history.setdefault(a_id, []).append({"date": date, "gf": a_goals, "ga": h_goals, "result": a_res})
        h2h_history.setdefault(h2h_key, []).append(h2h_out)

        if idx % 1000 == 0 and idx > 0:
            print(f"   {idx}/{len(df)} rows processed...")

    df.drop(columns=["date_parsed"], inplace=True, errors="ignore")
    print(f"   ✅ Rolling features computed for all {len(df)} rows.")
    return df


# ─────────────────────────────────────────────
# STEP 3 — Poisson calibrated odds
# ─────────────────────────────────────────────

def poisson_odds(lh, la, margin=BOOKIE_MARGIN):
    ph, pd_, pa = 0.0, 0.0, 0.0
    for h in range(8):
        for a in range(8):
            p = poisson.pmf(h, lh) * poisson.pmf(a, la)
            if h > a:
                ph += p
            elif h == a:
                pd_ += p
            else:
                pa += p
    tot = ph + pd_ + pa
    if tot == 0:
        return 3.0, 3.4, 3.0
    mf = 1 + margin / 3
    return round(1 / (ph / tot * mf), 2), round(1 / (pd_ / tot * mf), 2), round(1 / (pa / tot * mf), 2)


def generate_odds(df):
    print("\n🎲 STEP 3: Generating Poisson calibrated odds...")
    df["odds_home"] = None
    df["odds_draw"] = None
    df["odds_away"] = None

    for idx, row in df.iterrows():
        lh = max(0.3, float(row.get("home_xg", 1.5) or 1.5))
        la = max(0.3, float(row.get("away_xg", 1.1) or 1.1))
        oh, od, oa = poisson_odds(lh, la)
        df.at[idx, "odds_home"] = oh
        df.at[idx, "odds_draw"] = od
        df.at[idx, "odds_away"] = oa

        if idx % 2000 == 0 and idx > 0:
            print(f"   {idx}/{len(df)} rows done...")

    print(f"   ✅ Odds generated for {len(df)} rows.")
    return df


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

def run_pipeline():
    print("=" * 55)
    print("  FULL ENRICHMENT PIPELINE — Phase 5")
    print("=" * 55)

    print(f"\n📂 Loading {DATASET_PATH}...")
    df = pd.read_csv(DATASET_PATH)
    print(f"   {len(df)} rows loaded.")

    df = enrich_xg(df)
    df = compute_rolling(df)
    df = generate_odds(df)

    df.to_csv(DATASET_PATH, index=False)
    print(f"\n✅ Pipeline complete! {len(df)} rows saved to {DATASET_PATH}")

    # Quick stats
    real_xg = df[df["home_xg"] != 1.6].shape[0]
    print(f"   xG coverage : {real_xg}/{len(df)} ({real_xg/len(df)*100:.1f}%)")
    print(f"   Odds coverage: {df['odds_home'].notna().sum()}/{len(df)}")
    print(f"   Date range  : {df['date'].min()[:10]} → {df['date'].max()[:10]}")


if __name__ == "__main__":
    run_pipeline()

