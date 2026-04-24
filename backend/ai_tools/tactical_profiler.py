import os
import json
import time
import math
from datetime import datetime, timezone
import requests
from dotenv import load_dotenv
from .proxy_manager import proxy_manager

load_dotenv()

# ==========================================
# 1. AI FUSE SYSTEM & API KEYS
# ==========================================
API_KEYS_ENV = os.getenv("API_FOOTBALL_KEYS", os.getenv("API_FOOTBALL_KEY", ""))
API_FOOTBALL_KEYS = [k.strip() for k in API_KEYS_ENV.split(",") if k.strip()]
CURRENT_KEY_INDEX = 0

# We will profile all major leagues configured in main.py
TOP_LEAGUES = [2, 3, 39, 140, 135, 78, 61, 253, 71, 13] # CL, EL, PL, La Liga, Serie A, Bundes, Ligue 1, MLS, Brasileiro, Lib
CURRENT_SEASON = 2024 # Production Season

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DNA_FILE = os.path.join(BASE_DIR, "tactical_dna.json")

def rotate_key(silent=False):
    global CURRENT_KEY_INDEX
    if not API_FOOTBALL_KEYS: return
    CURRENT_KEY_INDEX = (CURRENT_KEY_INDEX + 1) % len(API_FOOTBALL_KEYS)
    if not silent:
        print(f"🔄 API Limit ! Rotation Key: {CURRENT_KEY_INDEX}")

def eject_current_key():
    global CURRENT_KEY_INDEX
    if not API_FOOTBALL_KEYS: return
    banned_key = API_FOOTBALL_KEYS.pop(CURRENT_KEY_INDEX)
    print(f"🚫 CLÉ BANNI/INVALIDE DÉTECTÉE ET ÉJECTÉE : {banned_key[:6]}***")
    if not API_FOOTBALL_KEYS:
        print("🚨 CRITIQUE: Toutes les clés API ont été bannies ou sont invalides.")
        return
    CURRENT_KEY_INDEX = CURRENT_KEY_INDEX % len(API_FOOTBALL_KEYS)

def get_headers():
    if not API_FOOTBALL_KEYS: return {}
    return {
        'x-apisports-key': API_FOOTBALL_KEYS[CURRENT_KEY_INDEX],
        'User-Agent': "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/437.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/437.36",
        'Accept': "application/json"
    }

def safe_api_call(url, params):
    global CURRENT_KEY_INDEX
    attempts = 0
    max_attempts = len(API_FOOTBALL_KEYS) if API_FOOTBALL_KEYS else 1
    
    while attempts < max_attempts and API_FOOTBALL_KEYS:
        proxy = proxy_manager.get_proxy()
        try:
            r = requests.get(url, headers=get_headers(), params=params, proxies=proxy, timeout=12)
            
            if r.status_code in [401, 403]:
                eject_current_key()
                if proxy: proxy_manager.report_status(proxy["http"], False)
                attempts += 1
                time.sleep(1)
                continue
                
            if r.status_code == 200:
                if proxy: proxy_manager.report_status(proxy["http"], True)
                data = r.json()
                if data.get("errors") and isinstance(data["errors"], dict):
                    if "requests" in data["errors"] or "rateLimit" in data["errors"]:
                        rotate_key(silent=False)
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
            
    return []

# ==========================================
# 2. PROFILER LOGIC
# ==========================================

def fetch_teams(league_id, season):
    url = "https://v3.football.api-sports.io/teams"
    params = {"league": league_id, "season": season}
    res = safe_api_call(url, params)
    return [t["team"] for t in res] if res else []

def fetch_team_fixtures(team_id, season, limit=20):
    url = "https://v3.football.api-sports.io/fixtures"
    params = {"team": team_id, "season": season, "status": "FT", "last": limit}
    return safe_api_call(url, params)

def fetch_fixture_statistics(fixture_id):
    url = "https://v3.football.api-sports.io/fixtures/statistics"
    params = {"fixture": fixture_id}
    return safe_api_call(url, params)

def fetch_standings(league_id, season):
    url = "https://v3.football.api-sports.io/standings"
    params = {"league": league_id, "season": season}
    res = safe_api_call(url, params)
    
    standings_map = {}
    if res and len(res) > 0 and "league" in res[0] and "standings" in res[0]["league"]:
        for group in res[0]["league"]["standings"]:
            for team_data in group:
                standings_map[team_data["team"]["id"]] = team_data["rank"]
    return standings_map

def extract_stat_value(stats_array, stat_type, default=0.0):
    for stat in stats_array:
        if stat["type"] == stat_type and stat["value"] is not None:
            val = str(stat["value"]).replace('%', '')
            try:
                return float(val)
            except:
                return default
    return default

def determine_opponent_tier(opponent_id, league_id, standings_cache):
    if league_id not in standings_cache:
        standings_cache[league_id] = fetch_standings(league_id, CURRENT_SEASON)
        
    rank = standings_cache[league_id].get(opponent_id)
    if not rank: return "unknown"
    if rank <= 6: return "top"
    elif rank <= 14: return "mid"
    else: return "bottom"

def calculate_tactical_dna(team_id, team_name, fixtures, standings_cache):
    if not fixtures: return None

    tiers = {
        "all": {"possession": 0, "corners": 0, "fouls": 0, "shots": 0, "goals": 0, "matches": 0},
        "top": {"possession": 0, "corners": 0, "fouls": 0, "shots": 0, "goals": 0, "matches": 0},
        "mid": {"possession": 0, "corners": 0, "fouls": 0, "shots": 0, "goals": 0, "matches": 0},
        "bottom": {"possession": 0, "corners": 0, "fouls": 0, "shots": 0, "goals": 0, "matches": 0}
    }

    print(f"Analyzing Situational DNA for {team_name}...")
    for f in fixtures:
        fixture_id = f["fixture"]["id"]
        league_id = f["league"]["id"]
        is_home = (f["teams"]["home"]["id"] == team_id)
        opponent_id = f["teams"]["away"]["id"] if is_home else f["teams"]["home"]["id"]
        tier = determine_opponent_tier(opponent_id, league_id, standings_cache)
        
        stats_response = fetch_fixture_statistics(fixture_id)
        time.sleep(1.5) # Anti-ban delay
        
        if not stats_response or len(stats_response) < 2: continue
            
        team_stats = None
        for sr in stats_response:
            if sr["team"]["id"] == team_id:
                team_stats = sr["statistics"]
                break
                
        if not team_stats: continue
            
        poss = extract_stat_value(team_stats, "Ball Possession", 50.0)
        corners = extract_stat_value(team_stats, "Corner Kicks", 0.0)
        fouls = extract_stat_value(team_stats, "Fouls", 0.0)
        shots = extract_stat_value(team_stats, "Total Shots", 0.0)
        goals = (f["goals"]["home"] if is_home else f["goals"]["away"]) or 0
        
        for t in ["all", tier]:
            if t in tiers:
                tiers[t]["possession"] += poss
                tiers[t]["corners"] += corners
                tiers[t]["fouls"] += fouls
                tiers[t]["shots"] += shots
                tiers[t]["goals"] += goals
                tiers[t]["matches"] += 1

    if tiers["all"]["matches"] == 0: return None

    dna_profile = {
        "team_name": team_name,
        "team_id": team_id,
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "situational_profiles": {}
    }

    for t, data in tiers.items():
        if data["matches"] == 0: continue
        avg_poss = data["possession"] / data["matches"]
        avg_corners = data["corners"] / data["matches"]
        avg_fouls = data["fouls"] / data["matches"]
        avg_shots = data["shots"] / data["matches"]
        avg_goals = data["goals"] / data["matches"]
        
        dna_profile["situational_profiles"][t] = {
            "matches_analyzed": data["matches"],
            "avg_possession": round(avg_poss, 2),
            "avg_corners": round(avg_corners, 2),
            "avg_shots": round(avg_shots, 2),
            "avg_goals": round(avg_goals, 2),
            "macro_indexes": {
                "domination": round((avg_poss / 50.0) * (avg_corners / 4.0), 2),
                "agressiveness": round(avg_fouls / 10.0, 2),
                "transition_danger": round(avg_goals / avg_shots, 3) if avg_shots > 0 else 0
            }
        }
    return dna_profile

def run_profiler():
    print("🚀 Starting Tactical DNA Profiler (V2 - Stealth Mode)")
    try:
        with open(DNA_FILE, 'r') as f: dna_store = json.load(f)
    except: dna_store = {}

    STANDINGS_CACHE = {}
    for league in TOP_LEAGUES:
        print(f"\n--- Profiling League {league} ---")
        teams = fetch_teams(league, CURRENT_SEASON)
        for team in teams:
            team_id, team_name = team["id"], team["name"]
            if str(team_id) in dna_store: continue
            
            fixtures = fetch_team_fixtures(team_id, CURRENT_SEASON, limit=10)
            dna = calculate_tactical_dna(team_id, team_name, fixtures, STANDINGS_CACHE)
            if dna:
                dna_store[str(team_id)] = dna
                with open(DNA_FILE, 'w') as f: json.dump(dna_store, f, indent=4)
                print(f"✅ DNA Saved for {team_name}")
            time.sleep(3) # Heavy stealth wait

if __name__ == "__main__":
    run_profiler()
