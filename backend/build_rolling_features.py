"""
Rolling Features Builder
=========================
Computes REAL features from historical match data to replace placeholders:
  - home_form / away_form: rolling win rate over last 5 matches (0-100 scale)
  - home_avg_gf / away_avg_gf: rolling avg goals scored (last 10 matches)
  - home_avg_ga / away_avg_ga: rolling avg goals conceded (last 10 matches)
  - h2h_edge: historical head-to-head advantage (home wins - away wins)
  - rest_days_home / rest_days_away: days since last match (fatigue proxy)

Run AFTER data mining and xG enrichment.
Saves enriched dataset to ml_dataset.csv (overwrites in place).
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(BASE_DIR, "ml_dataset.csv")

FORM_WINDOW = 5       # matches for rolling form
ROLLING_WINDOW = 10   # matches for avg GF/GA


def compute_rolling_features():
    print("📊 Loading dataset...")
    df = pd.read_csv(DATASET_PATH)
    print(f"📁 {len(df)} rows loaded.")

    # Sort chronologically
    df["date_parsed"] = pd.to_datetime(df["date"], utc=True, errors="coerce")
    df = df.sort_values("date_parsed").reset_index(drop=True)

    print("🔧 Computing rolling features per team...")

    # Initialize columns
    df["home_form"] = 50.0
    df["away_form"] = 50.0
    df["home_avg_gf"] = 0.0
    df["away_avg_gf"] = 0.0
    df["home_avg_ga"] = 0.0
    df["away_avg_ga"] = 0.0
    df["h2h_edge"] = 0.0
    df["rest_days_home"] = 7.0
    df["rest_days_away"] = 7.0

    # Build per-team history incrementally
    team_history = {}   # team_id -> list of {date, goals_for, goals_against, result}
    h2h_history = {}    # (home_id, away_id) -> [results]

    for idx, row in df.iterrows():
        h_id = int(row["home_team_id"])
        a_id = int(row["away_team_id"])
        h_goals = int(row["home_goals"])
        a_goals = int(row["away_goals"])
        date = row["date_parsed"]

        # ----- FORM -----
        def get_form(team_id, n=FORM_WINDOW):
            hist = team_history.get(team_id, [])
            recent = hist[-n:] if len(hist) >= n else hist
            if not recent:
                return 50.0
            return round((sum(1 for r in recent if r["result"] == "W") / len(recent)) * 100, 1)

        df.at[idx, "home_form"] = get_form(h_id)
        df.at[idx, "away_form"] = get_form(a_id)

        # ----- AVG GF / GA -----
        def get_avg(team_id, key, n=ROLLING_WINDOW):
            hist = team_history.get(team_id, [])
            recent = hist[-n:] if len(hist) >= n else hist
            if not recent:
                return 1.5 if key == "gf" else 1.1
            return round(np.mean([r[key] for r in recent]), 2)

        df.at[idx, "home_avg_gf"] = get_avg(h_id, "gf")
        df.at[idx, "home_avg_ga"] = get_avg(h_id, "ga")
        df.at[idx, "away_avg_gf"] = get_avg(a_id, "gf")
        df.at[idx, "away_avg_ga"] = get_avg(a_id, "ga")

        # ----- H2H EDGE -----
        h2h_key = (h_id, a_id)
        h2h = h2h_history.get(h2h_key, [])
        h_wins = sum(1 for r in h2h if r == "H")
        a_wins = sum(1 for r in h2h if r == "A")
        df.at[idx, "h2h_edge"] = h_wins - a_wins

        # ----- REST DAYS -----
        def get_rest(team_id):
            hist = team_history.get(team_id, [])
            if not hist:
                return 7.0
            last_date = hist[-1]["date"]
            if pd.isna(last_date) or pd.isna(date):
                return 7.0
            diff = (date - last_date).days
            return float(min(diff, 30))

        df.at[idx, "rest_days_home"] = get_rest(h_id)
        df.at[idx, "rest_days_away"] = get_rest(a_id)

        # ----- UPDATE HISTORY -----
        if h_goals > a_goals:
            h_result = "W"; a_result = "L"; h2h_outcome = "H"
        elif h_goals < a_goals:
            h_result = "L"; a_result = "W"; h2h_outcome = "A"
        else:
            h_result = "D"; a_result = "D"; h2h_outcome = "D"

        if h_id not in team_history:
            team_history[h_id] = []
        team_history[h_id].append({
            "date": date, "gf": h_goals, "ga": a_goals, "result": h_result
        })

        if a_id not in team_history:
            team_history[a_id] = []
        team_history[a_id].append({
            "date": date, "gf": a_goals, "ga": h_goals, "result": a_result
        })

        if h2h_key not in h2h_history:
            h2h_history[h2h_key] = []
        h2h_history[h2h_key].append(h2h_outcome)

        # Progress
        if idx % 200 == 0 and idx > 0:
            print(f"  ✅ Processed {idx}/{len(df)} rows...")

    # Drop temp column
    df.drop(columns=["date_parsed"], inplace=True, errors="ignore")

    df.to_csv(DATASET_PATH, index=False)
    print(f"\n✅ Rolling features computed for all {len(df)} rows.")
    print("Sample output:")
    sample_cols = ["fixture_id", "home_goals", "away_goals",
                   "home_form", "away_form", "home_avg_gf", "away_avg_gf",
                   "h2h_edge", "rest_days_home", "rest_days_away"]
    print(df[sample_cols].tail(10).to_string(index=False))


if __name__ == "__main__":
    compute_rolling_features()

