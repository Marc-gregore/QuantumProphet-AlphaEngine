import requests
from bs4 import BeautifulSoup
import time
import os
import json
import random
from datetime import datetime, timedelta

CACHE_FILE = "fbref_cache.json"

# Mapping rudimentary team names to FBref league URLs
# FBref URLs usually look like: https://fbref.com/en/comps/9/stats/Premier-League-Stats
LEAGUE_URLS = {
    39: "https://fbref.com/en/comps/9/stats/Premier-League-Stats", # Premier League
    140: "https://fbref.com/en/comps/12/stats/La-Liga-Stats",    # La Liga
    135: "https://fbref.com/en/comps/11/stats/Serie-A-Stats",   # Serie A
    78: "https://fbref.com/en/comps/20/stats/Bundesliga-Stats",  # Bundesliga
    61: "https://fbref.com/en/comps/13/stats/Ligue-1-Stats",    # Ligue 1
    94: "https://fbref.com/en/comps/32/stats/Primeira-Liga-Stats", # Portugal
    144: "https://fbref.com/en/comps/37/stats/Belgian-Pro-League-Stats", # Belgium
    203: "https://fbref.com/en/comps/26/stats/Super-Lig-Stats", # Turkey
    88: "https://fbref.com/en/comps/23/stats/Eredivisie-Stats", # Netherlands
    40: "https://fbref.com/en/comps/10/stats/Championship-Stats", # Championship
    197: "https://fbref.com/en/comps/27/stats/Super-League-Greece-Stats", # Greece
    262: "https://fbref.com/en/comps/31/stats/Liga-MX-Stats", # Mexico
    13: "https://fbref.com/en/comps/210/stats/Copa-Libertadores-Stats", # Libertadores
    2: "https://fbref.com/en/comps/8/stats/Champions-League-Stats", # Champions League
    3: "https://fbref.com/en/comps/19/stats/Europa-League-Stats", # Europa League
}

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
]

def load_cache():
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r") as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_cache(cache):
    with open(CACHE_FILE, "w") as f:
        json.dump(cache, f)

def get_fbref_stats(league_id):
    """
    Scrapes the main stats table from FBref for a given league.
    Returns a dictionary of team stats.
    """
    if league_id not in LEAGUE_URLS:
        return {}

    cache = load_cache()
    now = datetime.now()
    
    # Cache valid for 24 hours
    cache_key = str(league_id)
    if cache_key in cache:
        cached_time = datetime.fromisoformat(cache[cache_key]["timestamp"])
        if now - cached_time < timedelta(hours=24):
            print(f"📦 FBref: Using cached stats for league {league_id}")
            return cache[cache_key]["stats"]

    print(f"🔍 FBref: Scraping elite stats for league {league_id}...")
    url = LEAGUE_URLS[league_id]
    headers = {"User-Agent": random.choice(USER_AGENTS)}
    
    try:
        # Respectful delay
        time.sleep(random.uniform(2, 5))
        r = requests.get(url, headers=headers, timeout=15)
        if r.status_code != 200:
            print(f"❌ FBref: Error {r.status_code} fetching {url}")
            # Cache the failure to prevent spamming
            cache[cache_key] = {
                "timestamp": now.isoformat(),
                "stats": {}
            }
            save_cache(cache)
            return {}

        soup = BeautifulSoup(r.text, 'html.parser')
        # We look for the table 'stats_squads_standard_for'
        table = soup.find('table', {'id': 'stats_squads_standard_for'})
        if not table:
            # Fallback to any table with 'stats_table' class
            table = soup.find('table', class_='stats_table')
            
        if not table:
            print(f"❌ FBref: Could not find stats table for league {league_id}")
            cache[cache_key] = {
                "timestamp": now.isoformat(),
                "stats": {}
            }
            save_cache(cache)
            return {}

        league_stats = {}
        rows = table.find('tbody').find_all('tr')
        
        for row in rows:
            th = row.find('th', {'data-stat': 'team'})
            if not th: continue
            
            team_name = th.text.strip()
            
            # Extract key metrics
            stats = {
                "name": team_name,
                "matches_played": row.find('td', {'data-stat': 'games'}).text if row.find('td', {'data-stat': 'games'}) else "0",
                "xg_per_90": row.find('td', {'data-stat': 'xg_per90'}).text if row.find('td', {'data-stat': 'xg_per90'}) else "0.0",
                "xga_per_90": row.find('td', {'data-stat': 'xg_assist_per90'}).text if row.find('td', {'data-stat': 'xg_assist_per90'}) else "0.0", # This might be xAG
                "actual_xg": row.find('td', {'data-stat': 'xg'}).text if row.find('td', {'data-stat': 'xg'}) else "0.0",
                "npxg_per_90": row.find('td', {'data-stat': 'npxg_per90'}).text if row.find('td', {'data-stat': 'npxg_per90'}) else "0.0",
            }
            
            # Some leagues use different IDs or attributes for XGA (Against)
            # We often need to look at another table for 'Against' stats
            league_stats[team_name] = stats

        # Try to find xGA from the 'Against' table if possible
        table_against = soup.find('table', {'id': 'stats_squads_standard_against'})
        if table_against:
            rows_against = table_against.find('tbody').find_all('tr')
            for row in rows_against:
                th = row.find('th', {'data-stat': 'team'})
                if not th: continue
                team_name = th.text.strip()
                if team_name in league_stats:
                    league_stats[team_name]["xga"] = row.find('td', {'data-stat': 'xg'}).text if row.find('td', {'data-stat': 'xg'}) else "0.0"
                    league_stats[team_name]["xga_per_90"] = row.find('td', {'data-stat': 'xg_per90'}).text if row.find('td', {'data-stat': 'xg_per90'}) else "0.0"

        # Update cache
        cache[cache_key] = {
            "timestamp": now.isoformat(),
            "stats": league_stats
        }
        save_cache(cache)
        print(f"✅ FBref: Successfully scraped {len(league_stats)} teams for league {league_id}")
        return league_stats

    except Exception as e:
        print(f"❌ FBref: Scraping error: {e}")
        cache[cache_key] = {
            "timestamp": now.isoformat(),
            "stats": {}
        }
        save_cache(cache)
        return {}

def match_team_stats(api_team_name, league_stats):
    """
    Fuzzy match API-Sports team name to FBref team name
    """
    from thefuzz import process
    if not league_stats:
        return None
    
    choices = list(league_stats.keys())
    match, score = process.extractOne(api_team_name, choices)
    
    if score > 70:
        return league_stats[match]
    return None

if __name__ == "__main__":
    # Test
    stats = get_fbref_stats(39)
    print(json.dumps(stats.get("Arsenal"), indent=2))
    matched = match_team_stats("Arsenal FC", stats)
    print(f"Matched Arsenal FC -> {matched.get('name') if matched else 'None'}")

