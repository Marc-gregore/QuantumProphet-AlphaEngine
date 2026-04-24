import os
import json
import time
from datetime import datetime, timezone, timedelta
import requests
from dotenv import load_dotenv

# Import safe_api_call from ml_data_scraper
import sys
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(BASE_DIR)
from ai_tools.ml_data_scraper import safe_api_call

load_dotenv()

HISTORY_FILE = os.path.join(BASE_DIR, "predictions_history.json")

def load_history():
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

def save_history(history):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=4)

def fetch_fixture_result(fixture_id):
    """Fetch the actual score of a finished fixture."""
    url = f"https://v3.football.api-sports.io/fixtures"
    params = {"id": fixture_id}
    res = safe_api_call(url, params=params)
    
    if res and len(res) > 0:
        fixture_info = res[0]
        status = fixture_info["fixture"]["status"]["short"]
        if status in ["FT", "AET", "PEN"]:
            goals = fixture_info["goals"]
            return {
                "home": goals["home"],
                "away": goals["away"],
                "status": status,
                "winner": "HOME" if goals["home"] > goals["away"] else ("AWAY" if goals["away"] > goals["home"] else "DRAW")
            }
    return None

def update_results_job():
    print("🕒 Starting Results Service: Scanning for unclosed predictions...")
    
    while True:
        try:
            history = load_history()
            if not history:
                time.sleep(3600)
                continue
            
            updated = False
            now = datetime.now(timezone.utc)
            
            for pred in history:
                # If already hit or status is closed, skip
                if pred.get("success") is not None or pred.get("status") == "finished":
                    continue
                
                # Check if match has likely finished (commence_time + 3 hours)
                commence_time_str = pred.get("date")
                if not commence_time_str:
                    continue
                
                try:
                    commence_dt = datetime.fromisoformat(commence_time_str.replace("Z", "+00:00"))
                    if now < commence_dt + timedelta(hours=3):
                        continue # Still live or not started
                except:
                    continue

                fid = pred.get("id")
                if not fid:
                    continue

                print(f"🔍 Checking results for fixture {fid}...")
                result = fetch_fixture_result(fid)
                
                if result:
                    pred["final_score"] = f"{result['home']}-{result['away']}"
                    pred["status"] = "finished"
                    
                    # Determine accuracy
                    pred_data = pred.get("prediction", {})
                    if "1x2" in pred_data:
                        probs = pred_data["1x2"]
                        ai_winner = max(probs, key=probs.get).upper()
                        res_label = result["winner"] # HOME, AWAY, DRAW
                        pred["success"] = (ai_winner == res_label)
                    
                    print(f"✅ Closed Prediction {fid}: Result {pred['final_score']} | Hit: {pred.get('success')}")
                    updated = True
                
                time.sleep(1)

            if updated:
                save_history(history)
                print("💾 History updated with new results.")
                
                # Trigger self-correction calculation
                try:
                    from ai_tools.self_correction_engine import run_self_correction
                    run_self_correction()
                except Exception as e:
                    print(f"⚠️ Error triggering self-correction: {e}")
            
            print("💤 Results Service cycle complete. Sleeping for 1 hour.")
            time.sleep(3600)
            
        except Exception as e:
            print(f"❌ Results Service Error: {e}")
            time.sleep(600)

if __name__ == "__main__":
    update_results_job()

