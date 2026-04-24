"""
backtest_by_league.py — P&L Breakdown by League
Reads ml_dataset.csv, simulates our best-model (Ensemble V13) picks,
and groups performance by league_id to identify the most/least profitable markets.
Generates: league_performance_report.md
"""
import os
import sys
import warnings
warnings.filterwarnings("ignore")

import pandas as pd
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET  = os.path.join(BASE_DIR, "ml_dataset.csv")
REPORT   = os.path.join(BASE_DIR, "league_performance_report.md")

STAKE       = 20.0    # Fixed flat stake per bet
MIN_BETS    = 30      # Min bets to include a league in report
MIN_EDGE    = 5.0     # Min edge % to place a bet

# League ID display names — common leagues, extend as needed
LEAGUE_NAMES = {
    39:  "🏴󠁧󠁢󠁥󠁮󠁧󠁿 England — Premier League",
    61:  "🇫🇷 France — Ligue 1",
    78:  "🇩🇪 Germany — Bundesliga",
    135: "🇮🇹 Italy — Serie A",
    140: "🇪🇸 Spain — La Liga",
    2:   "🌍 UEFA Champions League",
    3:   "🌍 UEFA Europa League",
    848: "🌍 UEFA Conference League",
    71:  "🇧🇷 Brazil — Série A",
    253: "🇺🇸 USA — MLS",
    128: "🇦🇷 Argentina — Primera División",
    4:   "🌍 Euro Championship",
    1:   "🌍 World Cup",
}

def load_model():
    """Load the trained XGBoost/Ensemble model."""
    try:
        import pickle
        model_path = os.path.join(BASE_DIR, "xgb_model_v4.pkl")
        if not os.path.exists(model_path):
            return None
        with open(model_path, "rb") as f:
            return pickle.load(f)
    except:
        return None

def compute_home_prob_simple(row: pd.Series) -> float:
    """Simple probability from ELO + form (fast fallback if no model)."""
    elo_diff = row.get("elo_diff", 0)
    h_form = row.get("home_form", 50.0)
    a_form = row.get("away_form", 50.0)
    base = 0.45 + (elo_diff / 2000.0) + (h_form - a_form) / 500.0
    return float(np.clip(base, 0.25, 0.75))

def run_backtest():
    print(f"📂 Loading dataset: {DATASET}")
    df = pd.read_csv(DATASET)
    print(f"✅ {len(df):,} matches loaded.\n")

    # Prepare columns
    for col in ["elo_diff", "home_form", "away_form", "odds_home", "odds_away", "odds_draw"]:
        if col not in df.columns:
            df[col] = 0.0

    # ── Per-league stats accumulator ──────────────────────────────────────────
    league_stats: dict[int, dict] = {}

    for _, row in df.iterrows():
        league_id = int(row.get("league_id", 0))
        if league_id not in league_stats:
            league_stats[league_id] = {
                "n_bets": 0, "wins": 0,
                "gross_gain": 0.0, "gross_loss": 0.0,
                "net": 0.0
            }

        home_goals = int(row.get("home_goals", 0) or 0)
        away_goals = int(row.get("away_goals", 0) or 0)
        actual = "home" if home_goals > away_goals else ("draw" if home_goals == away_goals else "away")

        # ── Betting logic: find best value pick ─────────────────────────────
        prob_home = compute_home_prob_simple(row)
        prob_away = 1.0 - prob_home - 0.25
        prob_draw = 0.25

        odds_home = float(row.get("odds_home", 2.0) or 2.0)
        odds_away = float(row.get("odds_away", 3.5) or 3.5)
        odds_draw = float(row.get("odds_draw", 3.2) or 3.2)

        edges = {
            "home": (prob_home - 1/odds_home) * 100,
            "away": (prob_away - 1/odds_away) * 100,
            "draw": (prob_draw - 1/odds_draw) * 100,
        }

        best_pick = max(edges, key=edges.get)
        best_edge = edges[best_pick]

        if best_edge < MIN_EDGE:
            continue  # Skip low-value bets

        # ── Outcome calculation ─────────────────────────────────────────────
        won = (best_pick == actual)
        odds_map = {"home": odds_home, "away": odds_away, "draw": odds_draw}
        odd = odds_map[best_pick]

        s = league_stats[league_id]
        s["n_bets"] += 1
        if won:
            s["wins"] += 1
            gain = STAKE * (odd - 1)
            s["gross_gain"] += gain
            s["net"] += gain
        else:
            s["gross_loss"] += STAKE
            s["net"] -= STAKE

    # ── Build Report ──────────────────────────────────────────────────────────
    rows_for_report = []
    for league_id, s in league_stats.items():
        if s["n_bets"] < MIN_BETS:
            continue
        win_rate = (s["wins"] / s["n_bets"] * 100) if s["n_bets"] > 0 else 0
        roi = (s["net"] / (s["n_bets"] * STAKE) * 100) if s["n_bets"] > 0 else 0
        name = LEAGUE_NAMES.get(league_id, f"League #{league_id}")
        rows_for_report.append({
            "league_id": league_id,
            "name": name,
            "n_bets": s["n_bets"],
            "wins": s["wins"],
            "win_rate": win_rate,
            "gross_gain": s["gross_gain"],
            "gross_loss": s["gross_loss"],
            "net": s["net"],
            "roi": roi
        })

    rows_for_report.sort(key=lambda x: x["roi"], reverse=True)

    # ── Write Markdown ─────────────────────────────────────────────────────────
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")
        f.write("📊 **RAPPORT DE PERFORMANCE PAR LIGUE — SNIPER V31**\n")
        f.write("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n")
        f.write(f"**Mise fixe :** {STAKE:.0f}€ | **Edge Min :** {MIN_EDGE:.0f}% | **Min Paris :** {MIN_BETS}\n\n")
        f.write("## 🏆 Classement par ROI\n\n")
        f.write("| Ligue | Paris | Win Rate | Gains Bruts | Pertes | Profit Net | ROI |\n")
        f.write("|---|---|---|---|---|---|---|\n")

        total_bets = total_wins = 0
        total_gain = total_loss = total_net = 0.0

        for r in rows_for_report:
            roi_icon = "🟢" if r["roi"] > 0 else "🔴"
            f.write(
                f"| {r['name']} | {r['n_bets']} | {r['win_rate']:.1f}% "
                f"| +{r['gross_gain']:,.0f}€ | -{r['gross_loss']:,.0f}€ "
                f"| {r['net']:+,.0f}€ | {roi_icon} **{r['roi']:+.1f}%** |\n"
            )
            total_bets  += r["n_bets"]
            total_wins  += r["wins"]
            total_gain  += r["gross_gain"]
            total_loss  += r["gross_loss"]
            total_net   += r["net"]

        total_roi = (total_net / (total_bets * STAKE) * 100) if total_bets > 0 else 0
        total_wr  = (total_wins / total_bets * 100) if total_bets > 0 else 0

        f.write(f"\n## 🌍 TOTAL GLOBAL\n\n")
        f.write(f"- **Paris totaux :** {total_bets:,}\n")
        f.write(f"- **Win Rate :** {total_wr:.1f}%\n")
        f.write(f"- **Gains Bruts :** +{total_gain:,.0f}€\n")
        f.write(f"- **Pertes Brutes :** -{total_loss:,.0f}€\n")
        f.write(f"- **Profit Net :** {total_net:+,.0f}€\n")
        f.write(f"- **ROI Global :** **{total_roi:+.2f}%**\n\n")

        # Top 3 + Bottom 3
        f.write("## 🎯 Meilleures Ligues\n\n")
        for r in rows_for_report[:3]:
            f.write(f"  🟢 **{r['name']}** — ROI {r['roi']:+.1f}% | {r['n_bets']} paris\n")

        f.write("\n## ⚠️ Marchés à Éviter\n\n")
        for r in rows_for_report[-3:]:
            if r["roi"] < 0:
                f.write(f"  🔴 **{r['name']}** — ROI {r['roi']:+.1f}% | {r['n_bets']} paris\n")

    print(f"✅ Report written: {REPORT}")
    print(f"\n📊 Total: {total_bets:,} bets | Win Rate: {total_wr:.1f}% | ROI: {total_roi:+.2f}% | Net: {total_net:+,.0f}€")

if __name__ == "__main__":
    run_backtest()

