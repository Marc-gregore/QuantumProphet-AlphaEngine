import os
import sys
import threading
from dotenv import load_dotenv

# Add parent directory to sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import telegram_alerts
from ai_tools.ensemble_engine import EnsembleEngine

load_dotenv()

def verify_integration():
    print("🧪 STARTING ALERT SYSTEM INTEGRATION VERIFICATION...")
    
    # Mock Match Data
    match_data = {
        "id": "verify_test_123",
        "teams": {
            "home": {"name": "Test FC (Home)", "id": 101},
            "away": {"name": "United Stats (Away)", "id": 102}
        },
        "fixture": {"date": "2026-03-14T20:00:00+00:00", "id": "verify_test_123"},
        "league": {"name": "Integration League", "id": 999},
        "_best_odds": {"Home": 2.20, "Draw": 3.40, "Away": 3.10}
    }
    
    # Mock Probabilities
    prob_cache = {
        "home_win": 0.58,
        "draw": 0.22,
        "away_win": 0.20
    }
    
    # Mock Ensemble Reasoning
    ai_thoughts = [
        "✅ Ensemble V13: Accord fort entre XGBoost (62%) et Elo (55%)",
        "📊 Dixon-Coles balance le score vers un 2-1",
        "🕵️ Syndicate: Léger drop détecté sur le favori (-3%)"
    ]
    
    print("\n1️⃣ Testing: VALUE BET ALERT (Pre-Match / Confirmed)")
    try:
        telegram_alerts.notify_valuebet_async(
            match_data,
            prob_cache,
            edge=0.12,
            recommended_stake_pct=0.03,
            pick="HOME",
            tier="premium",
            ai_thoughts=ai_thoughts,
            is_final=True,
            consistent_score="2-1"
        )
        print("✅ ValueBet Async Triggered")
    except Exception as e:
        print(f"❌ ValueBet Alert Failed: {e}")

    print("\n2️⃣ Testing: LIVE SNIPER ALERT")
    try:
        live_thoughts = ["⚡ Physique Engine: Underdog domine en intensité", "📊 Proba de tenir le score: 72%"]
        telegram_alerts.notify_live_sniper(
            match_data,
            current_score="1-0",
            elapsed=72,
            ai_prob_not_lose=0.72,
            thoughts=live_thoughts
        )
        print("✅ Live Sniper Triggered")
    except Exception as e:
        print(f"❌ Live Sniper Alert Failed: {e}")

    print("\n3️⃣ Testing: SHARP MONEY / STEAMER ALERT")
    try:
        telegram_alerts.notify_sharp_alert(
            {"home_team": "Test FC", "away_team": "United Stats"},
            movement_type="SMART MONEY ACTION",
            drop_pct=0.12,
            ai_thoughts=["📉 Décrochage massif détecté sur les marchés asiatiques"]
        )
        print("✅ Sharp Alert Triggered")
    except Exception as e:
        print(f"❌ Sharp Alert Failed: {e}")

    print("\n📝 VERIFICATION COMPLETE. Check your Telegram for 3 messages.")

if __name__ == "__main__":
    verify_integration()

