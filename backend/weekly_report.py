"""
weekly_report.py — Weekly Performance Telegram Report
Reads predictions_history.json for the last 7 days and sends a structured
bilan summary to Telegram. Can be scheduled or called manually.
"""
import os
import json
import requests
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv

load_dotenv()

BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
HISTORY_FILE = os.path.join(BASE_DIR, "predictions_history.json")
BANKROLL_FILE = os.path.join(BASE_DIR, "bankroll.json")

TELEGRAM_TOKEN   = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

def load_history() -> list:
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

def load_bankroll() -> dict:
    if not os.path.exists(BANKROLL_FILE):
        return {"bankroll": 1000.0, "initial": 1000.0}
    try:
        with open(BANKROLL_FILE, "r") as f:
            return json.load(f)
    except:
        return {"bankroll": 1000.0, "initial": 1000.0}

def send_telegram(text: str):
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        print("⚠️ Telegram not configured. Printing report:\n")
        print(text)
        return
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        requests.post(url, json={
            "chat_id": TELEGRAM_CHAT_ID,
            "text": text,
            "parse_mode": "HTML"
        }, timeout=10)
        print("✅ Weekly report sent to Telegram.")
    except Exception as e:
        print(f"❌ Telegram error: {e}")

def generate_weekly_report(days: int = 7):
    """
    Compute stats for the last `days` days from predictions_history.json
    and send a Telegram summary.
    """
    history = load_history()
    bank = load_bankroll()
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days)

    # Filter relevant records
    finished = []
    pending  = []

    for record in history:
        try:
            match_date = datetime.fromisoformat(record.get("date", "").replace("Z", "+00:00"))
        except:
            continue

        if match_date < cutoff:
            continue

        status = record.get("status", "pending")
        if status == "finished":
            finished.append(record)
        elif status == "pending":
            pending.append(record)

    # Compute stats
    wins         = sum(1 for r in finished if r.get("success"))
    losses       = len(finished) - wins
    total_profit = sum(r.get("profit_loss", 0.0) for r in finished)
    win_rate     = (wins / len(finished) * 100) if finished else 0

    # Best win
    best = max(finished, key=lambda r: r.get("profit_loss", 0), default=None)
    worst = min(finished, key=lambda r: r.get("profit_loss", 0), default=None)

    # Bankroll
    current_bankroll = bank.get("bankroll", 1000.0)
    initial_bankroll = bank.get("initial", 1000.0)
    total_roi = ((current_bankroll - initial_bankroll) / initial_bankroll * 100)

    # Weekly ROI
    total_staked = sum(r.get("stake", 20.0) for r in finished)
    weekly_roi   = (total_profit / total_staked * 100) if total_staked > 0 else 0

    # Week period label
    week_start = (now - timedelta(days=days)).strftime("%d/%m")
    week_end   = now.strftime("%d/%m/%Y")

    trend_icon = "📈" if total_profit >= 0 else "📉"
    profit_str = f"+{total_profit:.2f}€" if total_profit >= 0 else f"{total_profit:.2f}€"

    text = (
        f"📊 <b>RAPPORT HEBDOMADAIRE — SNIPER V31</b> 📊\n"
        f"🗓️ <i>Période : {week_start} au {week_end}</i>\n"
        f"===============================\n"
        f"✅ <b>Matchs terminés :</b> {len(finished)}\n"
        f"⏳ <b>En attente :</b> {len(pending)}\n"
        f"===============================\n"
        f"🏆 <b>Victoires :</b> {wins}\n"
        f"💀 <b>Défaites :</b> {losses}\n"
        f"📊 <b>Taux de Réussite :</b> {win_rate:.1f}%\n"
        f"===============================\n"
        f"{trend_icon} <b>Profit de la Semaine :</b> {profit_str}\n"
        f"📈 <b>ROI Semaine :</b> {weekly_roi:+.1f}%\n"
        f"💼 <b>Bankroll Actuelle :</b> {current_bankroll:.2f}€\n"
        f"💹 <b>ROI Global :</b> {total_roi:+.1f}%\n"
        f"===============================\n"
    )

    if best and best.get("success"):
        text += (
            f"🥇 <b>Meilleur Paris :</b>\n"
            f"   ⚽ {best.get('home_team')} vs {best.get('away_team')}\n"
            f"   💰 Gain : +{best.get('profit_loss', 0):.2f}€\n"
        )

    if worst and not worst.get("success"):
        text += (
            f"💀 <b>Pire Paris :</b>\n"
            f"   ⚽ {worst.get('home_team')} vs {worst.get('away_team')}\n"
            f"   📉 Perte : {worst.get('profit_loss', 0):.2f}€\n"
        )

    text += (
        f"===============================\n"
        f"🤖 <i>Rapport généré automatiquement par Sniper IA V31</i>\n"
        f"🚀 <i>Bonne semaine à tous !</i>"
    )

    send_telegram(text)
    return text

if __name__ == "__main__":
    import sys
    days_arg = 7
    for arg in sys.argv[1:]:
        if arg.isdigit():
            days_arg = int(arg)

    print(f"📅 Generating weekly report for last {days_arg} days...")
    report_text = generate_weekly_report(days=days_arg)
    print("\nDONE.")

