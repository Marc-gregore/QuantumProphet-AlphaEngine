"""
result_checker.py â€” Post-Match Result Tracker
Checks completed fixtures in predictions_history.json and updates them
with real scores. Sends Win/Loss Telegram notifications.
Can run as a standalone script or be imported and called periodically.
"""
import os
import json
import requests
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HISTORY_FILE = os.path.join(BASE_DIR, "predictions_history.json")
BANKROLL_FILE = os.path.join(BASE_DIR, "bankroll.json")

# â”€â”€â”€ API Config â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
ODDS_API_KEY = os.getenv("ODDS_API_KEY", os.getenv("ODDS_API_KEYS", ""))
# We use API-Football for real scores
API_FOOTBALL_KEY = os.getenv("API_FOOTBALL_KEY", "d9dd87f2483861486fc588d85ec3a7f6")
API_FOOTBALL_URL = "https://v3.football.api-sports.io"

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# â”€â”€â”€ Bankroll Management â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
DEFAULT_BANKROLL = 1000.0

def load_bankroll() -> dict:
    if not os.path.exists(BANKROLL_FILE):
        return {"bankroll": DEFAULT_BANKROLL, "initial": DEFAULT_BANKROLL, "updated_at": datetime.now(timezone.utc).isoformat()}
    try:
        with open(BANKROLL_FILE, "r") as f:
            return json.load(f)
    except:
        return {"bankroll": DEFAULT_BANKROLL, "initial": DEFAULT_BANKROLL, "updated_at": datetime.now(timezone.utc).isoformat()}

def save_bankroll(data: dict):
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    with open(BANKROLL_FILE, "w") as f:
        json.dump(data, f, indent=4)

def update_bankroll(profit_loss: float):
    """Add/subtract profit_loss from the current bankroll."""
    bank = load_bankroll()
    bank["bankroll"] = round(bank["bankroll"] + profit_loss, 2)
    save_bankroll(bank)
    return bank["bankroll"]

# â”€â”€â”€ History Management â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def load_history() -> list:
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

def save_history(history: list):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=4, ensure_ascii=False)

# â”€â”€â”€ API Fetcher â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def get_fixture_result(fixture_id: str) -> dict | None:
    """Fetch real result from API-Football."""
    try:
        headers = {
            "x-apisports-key": API_FOOTBALL_KEY,
            "x-rapidapi-key": API_FOOTBALL_KEY,
            "x-rapidapi-host": "v3.football.api-sports.io"
        }
        url = f"{API_FOOTBALL_URL}/fixtures?id={fixture_id}"
        response = requests.get(url, headers=headers, timeout=10)
        data = response.json()
        fixtures = data.get("response", [])
        if not fixtures:
            return None
        fix = fixtures[0]
        status = fix.get("fixture", {}).get("status", {}).get("short", "")
        if status not in ["FT", "AET", "PEN"]:
            return None  # Not finished yet
        goals = fix.get("goals", {})
        return {
            "home_goals": int(goals.get("home", 0) or 0),
            "away_goals": int(goals.get("away", 0) or 0),
            "status": status
        }
    except Exception as e:
        print(f"  âš ï¸ Error fetching fixture {fixture_id}: {e}")
        return None

# â”€â”€â”€ Telegram Sender â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def send_result_alert(record: dict, success: bool, home_goals: int, away_goals: int,
                      profit_loss: float, new_bankroll: float):
    """Send Win or Loss post-match Telegram alert."""
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        return

    home_team = record.get("home_team", "?")
    away_team  = record.get("away_team", "?")
    pick = record.get("pick", "?").upper()
    stake = record.get("stake", 20.0)
    odd   = record.get("odd", 2.0)
    league = record.get("league", "")

    if success:
        icon = "âœ…"
        title = "WIN CONFIRMÃ‰"
        pl_line = f"ðŸ’° <b>GAIN : +{profit_loss:.2f}â‚¬</b>"
    else:
        icon = "âŒ"
        title = "RÃ‰SULTAT FINAL"
        pl_line = f"ðŸ“‰ <b>PERTE : {profit_loss:.2f}â‚¬</b>"

    text = (
        f"{icon} <b>{title} â€” SNIPER V31</b> {icon}\n"
        f"===============================\n"
        f"âš½ <b>Match :</b> {home_team} vs {away_team}\n"
        f"ðŸ† <b>Ligue :</b> {league}\n"
        f"===============================\n"
        f"ðŸŽ¯ <b>Prono :</b> {pick} | <b>Cote :</b> @{odd:.2f}\n"
        f"ðŸ“Š <b>Score RÃ©el :</b> {home_goals} - {away_goals}\n"
        f"===============================\n"
        f"{pl_line}\n"
        f"ðŸ’¼ <b>Bankroll :</b> {new_bankroll:.2f}â‚¬\n"
        f"===============================\n"
        f"<i>Suivi automatique Sniper IA V31</i>"
    )

    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        requests.post(url, json={
            "chat_id": TELEGRAM_CHAT_ID,
            "text": text,
            "parse_mode": "HTML"
        }, timeout=5)
        print(f"  ðŸ“¬ Telegram result alert sent for {home_team} vs {away_team}")
    except Exception as e:
        print(f"  âš ï¸ Telegram error: {e}")

# â”€â”€â”€ Core Logic â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def determine_success(pick: str, home_goals: int, away_goals: int) -> bool:
    """Check if our pick was correct."""
    pick = pick.upper()
    if pick in ("HOME", "DOMICILE", "1", "HOME_WIN"):
        return home_goals > away_goals
    elif pick in ("AWAY", "EXTÃ‰RIEUR", "2", "AWAY_WIN"):
        return away_goals > home_goals
    elif pick in ("DRAW", "NUL", "X"):
        return home_goals == away_goals
    elif pick in ("OVER_2.5", "OVER25", "OVER 2.5"):
        return (home_goals + away_goals) > 2
    elif pick in ("UNDER_2.5", "UNDER25", "UNDER 2.5"):
        return (home_goals + away_goals) <= 2
    return False

def calc_profit_loss(success: bool, stake: float, odd: float) -> float:
    if success:
        return round(stake * (odd - 1), 2)
    return round(-stake, 2)

def check_and_update_results(dry_run: bool = False) -> int:
    """
    Main entry: iterate pending predictions, fetch results from API,
    update history, and fire Telegram alerts.
    Returns count of updated records.
    """
    history = load_history()
    updated = 0

    # Only process pending records whose date has passed
    now = datetime.now(timezone.utc)

    for record in history:
        if record.get("status") != "pending":
            continue

        # Parse date â€” skip if not yet finished
        try:
            match_date = datetime.fromisoformat(record.get("date", "").replace("Z", "+00:00"))
            # Give a 2-hour buffer after kickoff
            if now < match_date + timedelta(hours=2):
                continue
        except:
            continue

        fixture_id = str(record.get("id", ""))
        print(f"ðŸ” Checking fixture {fixture_id} â€” {record.get('home_team')} vs {record.get('away_team')}")

        result = get_fixture_result(fixture_id)
        if not result:
            print(f"  â³ Not finished yet â€” skipping")
            continue

        home_goals = result["home_goals"]
        away_goals = result["away_goals"]
        pick = record.get("pick", "HOME")
        stake = float(record.get("stake", 20.0))
        odd   = float(record.get("odd", 2.0))

        success = determine_success(pick, home_goals, away_goals)
        profit_loss = calc_profit_loss(success, stake, odd)

        # Update the record
        record["status"]      = "finished"
        record["final_score"] = f"{home_goals}-{away_goals}"
        record["success"]     = success
        record["profit_loss"] = profit_loss

        updated += 1
        result_str = "âœ… WIN" if success else "âŒ LOSS"
        print(f"  {result_str}  P&L: {profit_loss:+.2f}â‚¬")

        if not dry_run:
            new_bankroll = update_bankroll(profit_loss)
            send_result_alert(record, success, home_goals, away_goals, profit_loss, new_bankroll)

    if not dry_run:
        save_history(history)

    print(f"\nðŸ“Š Result check done. Updated: {updated} records.")
    return updated

# â”€â”€â”€ CLI Entry â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
if __name__ == "__main__":
    import sys
    dry = "--dry-run" in sys.argv
    if dry:
        print("ðŸ”µ DRY RUN mode â€” no changes will be saved.\n")
    check_and_update_results(dry_run=dry)

