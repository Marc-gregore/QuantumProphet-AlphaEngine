import sqlite3
import json
import hashlib
from datetime import datetime, timezone, timedelta
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "valuebet_cache.db")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.executescript('''
        CREATE TABLE IF NOT EXISTS api_cache (
            url_hash TEXT PRIMARY KEY,
            url TEXT,
            params TEXT,
            response_json TEXT,
            timestamp DATETIME,
            expires_at DATETIME
        );
        CREATE TABLE IF NOT EXISTS fixtures_results (
            fixture_id INTEGER PRIMARY KEY,
            league_id INTEGER,
            home_id INTEGER,
            away_id INTEGER,
            home_goals INTEGER,
            away_goals INTEGER,
            match_date DATETIME,
            timestamp DATETIME
        );
        CREATE TABLE IF NOT EXISTS team_stats (
            team_id INTEGER PRIMARY KEY,
            stats_json TEXT,
            timestamp DATETIME
        );
        CREATE TABLE IF NOT EXISTS analysis_cache (
            fixture_id TEXT PRIMARY KEY,
            result_json TEXT,
            timestamp DATETIME,
            expires_at DATETIME
        );
    ''')
    conn.commit()
    conn.close()

def _generate_hash(url, params):
    hash_str = url
    if params:
        # Sort params to ensure consistent hashing
        try:
            sorted_params = sorted(params.items())
            hash_str += "?" + "&".join([f"{k}={v}" for k, v in sorted_params])
        except Exception:
            hash_str += str(params)
    return hashlib.md5(hash_str.encode('utf-8')).hexdigest()

def get_cached_request(url, params=None):
    try:
        url_hash = _generate_hash(url, params)
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT response_json, expires_at FROM api_cache WHERE url_hash = ?
        ''', (url_hash,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            response_json, expires_at_str = row
            expires_at = datetime.fromisoformat(expires_at_str)
            
            if datetime.now(timezone.utc) < expires_at:
                print(f"📦 Cache Hit (SQLite): {url}")
                return json.loads(response_json)
            else:
                # Expired cache cleanup
                conn = sqlite3.connect(DB_PATH)
                cursor = conn.cursor()
                cursor.execute('DELETE FROM api_cache WHERE url_hash = ?', (url_hash,))
                conn.commit()
                conn.close()
                
        return None
    except Exception as e:
        print(f"⚠️ SQLite Cache Error (get): {e}")
        return None

def set_cached_request(url, params, data, ttl_seconds):
    try:
        url_hash = _generate_hash(url, params)
        now = datetime.now(timezone.utc)
        expires_at = datetime.fromtimestamp(now.timestamp() + ttl_seconds, tz=timezone.utc).isoformat()
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO api_cache 
            (url_hash, url, params, response_json, timestamp, expires_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            url_hash, 
            url, 
            json.dumps(params) if params else None, 
            json.dumps(data), 
            now.isoformat(), 
            expires_at
        ))
        
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"⚠️ SQLite Cache Error (set): {e}")

def save_fixture_result(fixture_id, league_id, home_id, away_id, home_goals, away_goals, match_date):
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        now = datetime.now(timezone.utc).isoformat()
        cursor.execute('''
            INSERT OR REPLACE INTO fixtures_results 
            (fixture_id, league_id, home_id, away_id, home_goals, away_goals, match_date, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (fixture_id, league_id, home_id, away_id, home_goals, away_goals, match_date, now))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"⚠️ SQLite Error (save_result): {e}")

def get_team_results(team_id, limit=20):
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        # Get matches where team is home or away
        cursor.execute('''
            SELECT home_id, away_id, home_goals, away_goals, match_date 
            FROM fixtures_results 
            WHERE home_id = ? OR away_id = ?
            ORDER BY match_date DESC
            LIMIT ?
        ''', (team_id, team_id, limit))
        rows = cursor.fetchall()
        conn.close()
        
        results = []
        for row in rows:
            results.append({
                "home_id": row[0],
                "away_id": row[1],
                "goals_home": row[2],
                "goals_away": row[3],
                "date": row[4]
            })
        return results
    except Exception as e:
        print(f"⚠️ SQLite Error (get_results): {e}")
        return []

def set_team_stats(team_id, stats):
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        stats_json = json.dumps(stats)
        cursor.execute('''
            INSERT OR REPLACE INTO team_stats (team_id, stats_json, timestamp)
            VALUES (?, ?, ?)
        ''', (team_id, stats_json, datetime.now()))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"⚠️ SQLite Error (set_team_stats): {e}")

def get_cached_stats(team_id):
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('SELECT stats_json, timestamp FROM team_stats WHERE team_id = ?', (team_id,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            stats_json, timestamp_str = row
            # 24h TTL to ensure stats stay relatively fresh but significantly reduce API load
            try:
                cache_time = datetime.fromisoformat(timestamp_str)
                if datetime.now() - cache_time > timedelta(hours=24):
                    return None
            except:
                pass
            return json.loads(stats_json)
        return None
    except Exception as e:
        print(f"⚠️ SQLite Error (get_cached_stats): {e}")
        return None

def get_analysis_cache(fixture_id):
    """Retrieves persistent AI analysis for a match."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('SELECT result_json, expires_at FROM analysis_cache WHERE fixture_id = ?', (str(fixture_id),))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            result_json, expires_at_str = row
            expires_at = datetime.fromisoformat(expires_at_str)
            if datetime.now(timezone.utc) < expires_at:
                return json.loads(result_json)
        return None
    except Exception as e:
        print(f"⚠️ SQLite Error (get_analysis): {e}")
        return None

def set_analysis_cache(fixture_id, result_data, ttl_hours=4):
    """Saves persistent AI analysis for a match."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        now = datetime.now(timezone.utc)
        expires_at = (now + timedelta(hours=ttl_hours)).isoformat()
        
        cursor.execute('''
            INSERT OR REPLACE INTO analysis_cache (fixture_id, result_json, timestamp, expires_at)
            VALUES (?, ?, ?, ?)
        ''', (str(fixture_id), json.dumps(result_data), now.isoformat(), expires_at))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"⚠️ SQLite Error (set_analysis): {e}")

def get_all_matches_analyzed():
    """
    Returns the latest batch of matches from The-Odds-API cache.
    Used as a secondary signal source for Alpha Predator when the Elite monitor
    has no live data. Returns matches with their odds structure.
    """
    # Map The-Odds-API sport_key -> numeric league_id (API-Sports convention)
    SPORT_KEY_TO_LEAGUE = {
        "soccer_epl": 39,
        "soccer_spain_la_liga": 140,
        "soccer_germany_bundesliga": 78,
        "soccer_italy_serie_a": 135,
        "soccer_france_ligue_one": 61,
        "soccer_uefa_champs_league": 2,
        "soccer_uefa_europa_league": 3,
        "soccer_netherlands_eredivisie": 88,
        "soccer_usa_mls": 253,
        "soccer_turkey_super_league": 203,
        "soccer_argentina_primera_division": 128,
        "soccer_brazil_campeonato": 71,
        "soccer_portugal_primeira_liga": 94,
        "soccer_mexico_ligamx": 262,
    }

    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        # Fetch the most recent Odds-API responses (last 6 hours)
        since = (datetime.now(timezone.utc) - timedelta(hours=6)).isoformat()
        cursor.execute(
            "SELECT response_json FROM api_cache WHERE url LIKE '%the-odds-api.com%' AND timestamp > ? ORDER BY timestamp DESC LIMIT 20",
            (since,)
        )
        rows = cursor.fetchall()
        conn.close()
        
        matches = []
        seen_ids = set()
        for (res_json,) in rows:
            try:
                data = json.loads(res_json)
                if not isinstance(data, list):
                    continue
                for m in data:
                    m_id = m.get("id")
                    sport_key = m.get("sport_key", "")
                    league_id = SPORT_KEY_TO_LEAGUE.get(sport_key, 0)
                    if not m_id or m_id in seen_ids:
                        continue
                    seen_ids.add(m_id)
                    # Build steamer_data from bookmaker odds if available
                    bookmakers = m.get("bookmakers", [])
                    home_prices = []
                    away_prices = []
                    for bk in bookmakers:
                        for mkt in bk.get("markets", []):
                            if mkt.get("key") == "h2h":
                                for outcome in mkt.get("outcomes", []):
                                    if outcome.get("name") == m.get("home_team"):
                                        home_prices.append(float(outcome.get("price", 0)))
                                    elif outcome.get("name") == m.get("away_team"):
                                        away_prices.append(float(outcome.get("price", 0)))
                    
                    avg_h = sum(home_prices) / len(home_prices) if home_prices else 0
                    avg_a = sum(away_prices) / len(away_prices) if away_prices else 0
                    
                    matches.append({
                        "id": m_id,
                        "home_team": m.get("home_team"),
                        "away_team": m.get("away_team"),
                        "league_id": league_id,
                        "xg_home": 1.3,
                        "xg_away": 1.1,
                        "latest": {
                            "Home Win": avg_h,
                            "Away Win": avg_a
                        },
                        "steamer_data": {},
                        "alpha_metrics": {}
                    })
            except Exception:
                continue
        return matches
    except Exception as e:
        print(f"⚠️ get_all_matches_analyzed error: {e}")
        return []

init_db()
