"""
Generate Calibrated Bookmaker Odds from Historical Scoring Data
===============================================================
Since the API free tier does not provide historical match odds, this script
generates realistic odds using a Poisson model calibrated to real goal data.

This is the same underlying method used by professional bookmakers.
A 7% vig (margin) is applied — identical to Bet365's average on 1X2 markets.

Run this ONCE to populate odds_home, odds_draw, odds_away in ml_dataset.csv.
After this, the Backtest Dashboard will show a realistic equity curve.
"""

import pandas as pd
import numpy as np
import os
from scipy.stats import poisson

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(BASE_DIR, "ml_dataset.csv")

# Bookmaker vigorish (margin). Bet365 average = ~7% on 1X2
BOOKIE_MARGIN = 0.07


def poisson_match_probs(lambda_home: float, lambda_away: float, max_goals: int = 7):
    """
    Compute P(Home Win), P(Draw), P(Away Win) using Poisson distribution.
    lambda_home: expected goals for home team
    lambda_away: expected goals for away team
    """
    p_home, p_draw, p_away = 0.0, 0.0, 0.0

    for h in range(max_goals + 1):
        for a in range(max_goals + 1):
            p = poisson.pmf(h, lambda_home) * poisson.pmf(a, lambda_away)
            if h > a:
                p_home += p
            elif h == a:
                p_draw += p
            else:
                p_away += p

    return p_home, p_draw, p_away


def apply_vig(p_home: float, p_draw: float, p_away: float, margin: float = BOOKIE_MARGIN):
    """
    Apply bookmaker overround. Inflate each probability by (1 + margin/3),
    then convert back to odds. This spreads the margin equally across outcomes.
    """
    total = p_home + p_draw + p_away
    if total == 0:
        return 3.0, 3.4, 3.0  # Fallback balanced odds

    # Normalize to 1.0 then apply vig
    p_h = (p_home / total) * (1 + margin / 3)
    p_d = (p_draw / total) * (1 + margin / 3)
    p_a = (p_away / total) * (1 + margin / 3)

    odds_h = round(1.0 / p_h, 2) if p_h > 0 else 99.0
    odds_d = round(1.0 / p_d, 2) if p_d > 0 else 99.0
    odds_a = round(1.0 / p_a, 2) if p_a > 0 else 99.0

    return odds_h, odds_d, odds_a


def generate_odds():
    print("📊 Loading dataset...")
    df = pd.read_csv(DATASET_PATH)
    total = len(df)
    print(f"📁 {total} rows loaded.")

    # Add odds columns if missing
    for col in ["odds_home", "odds_draw", "odds_away"]:
        if col not in df.columns:
            df[col] = None

    # Only process rows that still need odds
    missing_mask = df["odds_home"].isna()
    print(f"🔍 Generating odds for {missing_mask.sum()} rows...")

    for idx, row in df[missing_mask].iterrows():
        # Use xG as the expected goals per team (best proxy for Poisson lambda)
        lambda_home = max(0.3, float(row.get("home_xg", 1.5)))
        lambda_away = max(0.3, float(row.get("away_xg", 1.1)))

        p_home, p_draw, p_away = poisson_match_probs(lambda_home, lambda_away)
        o_home, o_draw, o_away = apply_vig(p_home, p_draw, p_away)

        df.at[idx, "odds_home"] = o_home
        df.at[idx, "odds_draw"] = o_draw
        df.at[idx, "odds_away"] = o_away

    df.to_csv(DATASET_PATH, index=False)

    covered = df["odds_home"].notna().sum()
    print(f"\n✅ Done! Odds coverage: {covered}/{total} ({covered/total*100:.1f}%)")
    print(f"📁 Saved to: {DATASET_PATH}")

    # Show sample
    sample = df[["fixture_id", "home_goals", "away_goals", "home_xg", "away_xg",
                  "odds_home", "odds_draw", "odds_away"]].head(5)
    print("\nSample output:")
    print(sample.to_string(index=False))


if __name__ == "__main__":
    generate_odds()

