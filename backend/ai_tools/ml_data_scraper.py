import os
import json
import time
import requests
from datetime import datetime, timedelta
import csv
from dotenv import load_dotenv
import elo_engine
from .proxy_manager import proxy_manager

# Load environment variables
load_dotenv()

# ==========================================
# 1. AI FUSE SYSTEM & API KEYS
# ==========================================
API_KEYS_ENV = os.getenv("API_FOOTBALL_KEYS", os.getenv("API_FOOTBALL_KEY", ""))
API_FOOTBALL_KEYS = [k.strip() for k in API_KEYS_ENV.split(",") if k.strip()]
CURRENT_KEY_INDEX = 0

def rotate_key():
    global CURRENT_KEY_INDEX
    if not API_FOOTBALL_KEYS: return
    CURRENT_KEY_INDEX = (CURRENT_KEY_INDEX + 1) % len(API_FOOTBALL_KEYS)
    print(f"🔄 ML API Limit! Rotation Key: {CURRENT_KEY_INDEX}")

def eject_current_key():
    global CURRENT_KEY_INDEX
    if not API_FOOTBALL_KEYS: return
    banned_key = API_FOOTBALL_KEYS.pop(CURRENT_KEY_INDEX)
    print(f"🚫 ML SCRAPER - CLÉ BANNI/INVALIDE ÉJECTÉE : {banned_key[:6]}***")
    if not API_FOOTBALL_KEYS:
        print("🚨 CRITIQUE: Le Scraper n'a plus aucune clé API valide.")
        return
    CURRENT_KEY_INDEX = CURRENT_KEY_INDEX % len(API_FOOTBALL_KEYS)

def safe_api_call(url, params=None):
    global CURRENT_KEY_INDEX
    attempts = 0
    max_attempts = len(API_FOOTBALL_KEYS) if API_FOOTBALL_KEYS else 1
    
    while attempts < max_attempts:
        if not API_FOOTBALL_KEYS:
            print("❌ ML Scraper: Plus de clé API dispo.")
            return []
            
        headers = {
            'x-apisports-key': API_FOOTBALL_KEYS[CURRENT_KEY_INDEX],
            'User-Agent': "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/437.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/437.36",
            'Accept': "application/json"
        }
        
        proxy = proxy_manager.get_proxy()
        
        try:
            r = requests.get(url, headers=headers, params=params, proxies=proxy, timeout=15)
            
            if r.status_code in [401, 403]:
                eject_current_key()
                if proxy: proxy_manager.report_status(proxy["http"], False)
                attempts += 1
                time.sleep(1)
                continue
                
            if r.status_code == 200:
                if proxy: proxy_manager.report_status(proxy["http"], True)
                data = r.json()
                if data and data.get("errors") and isinstance(data["errors"], dict):
                    if "requests" in data["errors"] or "rateLimit" in data["errors"]:
                        rotate_key()
                        attempts += 1
                        time.sleep(1)
                        continue
                    elif "token" in data["errors"] or "key" in data["errors"]:
                        eject_current_key()
                        attempts += 1
                        time.sleep(1)
                        continue
                if "response" in data:
                    return data["response"]
            
            if proxy: proxy_manager.report_status(proxy["http"], False)
            return []
        except Exception as e:
            if proxy: proxy_manager.report_status(proxy["http"], False)
            print(f"Request Error to {url}: {e}")
            attempts += 1
            time.sleep(1)
            
    return []

# ==========================================
# 2. ML SCRAPER LOGIC & AUTO-PURGE
# ==========================================

CSV_FILENAME = "ml_dataset.csv"
PURGE_MONTHS = 6  # Keep only the last 6 months of data

TOP_LEAGUES = [39, 140, 135, 78, 61] # Extended leagues
CURRENT_SEASON = 2025 # Matches 2026 timeline

def init_csv():
    # If file doesn't exist, create it with headers
    if not os.path.exists(CSV_FILENAME):
        with open(CSV_FILENAME, mode='w', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerow([
                "fixture_id", "date", "league_id", 
                "home_team_id", "home_team", "away_team_id", "away_team",
                "home_goals", "away_goals",
                "home_form", "away_form",
                "home_avg_gf", "away_avg_gf",
                "home_avg_ga", "away_avg_ga",
                "home_xg", "away_xg",
                "home_possession", "away_possession",
                "home_shots_target", "away_shots_target",
                "elo_diff"
            ])

def get_existing_fixture_ids():
    if not os.path.exists(CSV_FILENAME):
        return set()
    ids = set()
    with open(CSV_FILENAME, mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        for row in reader:
            ids.add(int(row["fixture_id"]))
    return ids

def auto_purge_dataset():
    """Removes matches older than PURGE_MONTHS from the CSV."""
    if not os.path.exists(CSV_FILENAME):
        return
        
    cutoff_date = datetime.now() - timedelta(days=30 * PURGE_MONTHS)
    valid_rows = []
    purged_count = 0
    
    with open(CSV_FILENAME, mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        headers = reader.fieldnames
        for row in reader:
            # Parse date: 2023-08-11T19:00:00+00:00
            date_str = row["date"].split("T")[0]
            try:
                row_date = datetime.strptime(date_str, "%Y-%m-%d")
                if row_date >= cutoff_date:
                    valid_rows.append(row)
                else:
                    purged_count += 1
            except Exception:
                # If date parsing fails, keep it to be safe
                valid_rows.append(row)
                
    if purged_count > 0:
        print(f"ðŸ§¹ AUTO-PURGE: Removed {purged_count} matches older than {PURGE_MONTHS} months (Disk & RAM optimized).")
        with open(CSV_FILENAME, mode='w', newline='', encoding='utf-8') as file:
            writer = csv.DictWriter(file, fieldnames=headers)
            writer.writeheader()
            writer.writerows(valid_rows)

def fetch_statistics(fixture_id):
    """Fetch fixture statistics, specifically xG, Possession, and Shots on Target."""
    url = "https://v3.football.api-sports.io/fixtures/statistics"
    res = safe_api_call(url, params={"fixture": fixture_id})
    stats = {
        "home": {"xg": 0.0, "possession": 50, "shots_target": 0},
        "away": {"xg": 0.0, "possession": 50, "shots_target": 0}
    }
    
    if len(res) >= 2:
        home_data = res[0]["statistics"]
        away_data = res[1]["statistics"]
        
        for item in home_data:
            if item["type"] == "expected_goals": stats["home"]["xg"] = float(item["value"] or 0)
            if item["type"] == "Ball Possession": stats["home"]["possession"] = int(str(item["value"]).replace("%", "") or 50)
            if item["type"] == "Shots on Goal": stats["home"]["shots_target"] = int(item["value"] or 0)
            
        for item in away_data:
            if item["type"] == "expected_goals": stats["away"]["xg"] = float(item["value"] or 0)
            if item["type"] == "Ball Possession": stats["away"]["possession"] = int(str(item["value"]).replace("%", "") or 50)
            if item["type"] == "Shots on Goal": stats["away"]["shots_target"] = int(item["value"] or 0)
            
    return stats

def calculate_historical_form(team_id, before_date_str, all_fixtures):
    """
    Calculates the 20-match weighted form for a team BEFORE a specific match date.
    Uses exponential decay for recent matches.
    """
    # Parse target date
    target_dt = datetime.fromisoformat(before_date_str.replace("Z", "+00:00"))
    
    # Filter matches for this team that happened BEFORE the target date
    past_matches = []
    for f in all_fixtures:
        f_dt = datetime.fromisoformat(f["fixture"]["date"].replace("Z", "+00:00"))
        if f_dt < target_dt and (f["teams"]["home"]["id"] == team_id or f["teams"]["away"]["id"] == team_id):
            past_matches.append(f)
    
    # Sort by date descending (most recent first)
    past_matches.sort(key=lambda x: x["fixture"]["date"], reverse=True)
    
    # Take last 20
    fixtures_20 = past_matches[:20]
    
    weighted_pts = 0
    total_weight = 0
    gf_total, ga_total = 0, 0
    
    for i, f in enumerate(fixtures_20):
        weight = 0.9 ** i 
        side = 'home' if f['teams']['home']['id'] == team_id else 'away'
        opp = 'away' if side == 'home' else 'home'
        gf = f['goals'].get(side) or 0
        ga = f['goals'].get(opp) or 0
        
        gf_total += gf
        ga_total += ga
        
        pts = 3 if gf > ga else (1 if gf == ga else 0)
        weighted_pts += pts * weight
        total_weight += 3 * weight
        
    # Calculate Days of Rest
    days_rest = 7
    if fixtures_20:
        last_match_dt = datetime.fromisoformat(fixtures_20[0]['fixture']['date'].replace("Z", "+00:00"))
        days_rest = (target_dt - last_match_dt).days
        
    n = len(fixtures_20) if fixtures_20 else 1
    raw_form = weighted_pts / total_weight if total_weight > 0 else 0.5
    
    fatigue_modifier = 1.0
    if days_rest < 3:
        fatigue_modifier = 0.85
    elif days_rest == 3:
        fatigue_modifier = 0.95
    elif days_rest > 6:
        fatigue_modifier = 1.05
        
    form = raw_form * fatigue_modifier
    return {
        "form": form,
        "avg_gf": gf_total / n,
        "avg_ga": ga_total / n
    }

def scrape_ml_data():
    print("ðŸš€ DÃ©marrage du ML Data Scraper (Deep Intel Edition)...")
    init_csv()
    auto_purge_dataset()
    
    existing_ids = get_existing_fixture_ids()
    new_records = []
    
    for league in TOP_LEAGUES:
        print(f"ðŸ“¡ Step 1: Fetching ALL season fixtures for League {league} for historical context...")
        url_all = "https://v3.football.api-sports.io/fixtures"
        all_season_fixtures = safe_api_call(url_all, params={"league": league, "season": CURRENT_SEASON})
        
        if not all_season_fixtures:
            print(f"âš ï¸ No fixtures found for league {league}")
            continue

        # Filter for completed matches to scrape advanced stats
        completed_matches = [f for f in all_season_fixtures if f["fixture"]["status"]["short"] == "FT"]
        
        for fix in completed_matches:
            fix_id = fix["fixture"]["id"]
            if fix_id in existing_ids:
                continue
                
            print(f"ðŸ” Deep Scraping Match {fix_id} ({fix['teams']['home']['name']} vs {fix['teams']['away']['name']})...")
            
            # Phase 1: Historical Roll-up (Form)
            h_id = fix["teams"]["home"]["id"]
            a_id = fix["teams"]["away"]["id"]
            match_date = fix["fixture"]["date"]
            
            h_form_stats = calculate_historical_form(h_id, match_date, all_season_fixtures)
            a_form_stats = calculate_historical_form(a_id, match_date, all_season_fixtures)
            
            # Phase 2: Live Match Stats
            stats = fetch_statistics(fix_id)
            
            # Phase 3: ELO difference
            h_elo = elo_engine.elo_engine.get_rating(h_id)
            a_elo = elo_engine.elo_engine.get_rating(a_id)
            elo_diff = h_elo - a_elo
            
            record = [
                fix_id,
                match_date,
                league,
                h_id,
                fix["teams"]["home"]["name"],
                a_id,
                fix["teams"]["away"]["name"],
                fix["goals"]["home"],
                fix["goals"]["away"],
                h_form_stats["form"],
                a_form_stats["form"],
                h_form_stats["avg_gf"],
                a_form_stats["avg_gf"],
                h_form_stats["avg_ga"],
                a_form_stats["avg_ga"],
                stats["home"]["xg"],
                stats["away"]["xg"],
                stats["home"]["possession"],
                stats["away"]["possession"],
                stats["home"]["shots_target"],
                stats["away"]["shots_target"],
                elo_diff
            ]
            
            new_records.append(record)
            time.sleep(0.5)
            
            if len(new_records) >= 10:
                with open(CSV_FILENAME, mode='a', newline='', encoding='utf-8') as file:
                    writer = csv.writer(file)
                    writer.writerows(new_records)
                print(f"ðŸ’¾ Batched Save: {len(new_records)} matches.")
                new_records = []
                
    # Final save
    if new_records:
        with open(CSV_FILENAME, mode='a', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerows(new_records)
        print(f"ðŸ’¾ Sauvegarde finale de {len(new_records)} matchs dans {CSV_FILENAME}.")
        
    print("âœ… ML Data Scraper terminÃ© avec succÃ¨s.")

if __name__ == "__main__":
    scrape_ml_data()

