import asyncio
import json
import os
import time
import random
from datetime import datetime
from typing import Dict, Any, List, Optional
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

# ==========================================
# 🕵️ GLOBAL monitor ENGINE (SOFASCORE)
# ==========================================

SOFA_BASE_URL = "https://www.sofascore.com"
FOOTBALL_LIVE_URL = "https://www.sofascore.com/football"
BASKETBALL_LIVE_URL = "https://www.sofascore.com/basketball"

ALERTS_FILE = os.path.join(os.path.dirname(__file__), "syndicate_alerts_live.json")

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
]

class Globalmonitor:
    def __init__(self):
        self.alerts: Dict[str, Any] = {} # { "team_name": { "status": "...", "reason": "..." } }
        self.match_data: Dict[str, Any] = {} # { "match_id": { ... } }
        self.is_running = False

    async def handle_response(self, response):
        url = response.url
        try:
            if "api/v1" in url and "json" in response.headers.get("content-type", "").lower():
                # 1. Intercept SCHEDULED EVENTS (Fixtures)
                if "scheduled-events" in url:
                    data = await response.json()
                    events = data.get("events", [])
                    for ev in events:
                        m_id = str(ev.get("id"))
                        h = ev.get("homeTeam", {}).get("name")
                        a = ev.get("awayTeam", {}).get("name")
                        self.match_data[m_id] = {"home": h, "away": a, "id": m_id}
                    print(f"[GLOBAL] Intercepted {len(events)} fixtures from {url[-10:]}")

                # 2. Intercept LINEUPS
                elif "lineups" in url:
                    data = await response.json()
                    m_id = url.split("/")[-2]
                    match = self.match_data.get(m_id, {"home": "Unknown", "away": "Unknown"})
                    
                    confirmed = data.get("confirmed", False)
                    if confirmed:
                        print(f"[GLOBAL] LINEUPS CONFIRMED for {match['home']} vs {match['away']}")
                    
                    # Missing players (Injuries/Suspensions)
                    for side_key in ["home", "away"]:
                        missing = data.get(side_key, {}).get("missingPlayers", [])
                        if missing:
                            team_name = match[side_key]
                            players = []
                            for p in missing:
                                p_name = p.get("player", {}).get("name", "Unknown")
                                p_type = p.get("type", "Unknown") # 'missing' or 'suspended'
                                players.append(f"{p_name} ({p_type})")
                            
                            reason = ", ".join(players)
                            print(f"[ALERT] {team_name} MISSING: {reason}")
                            self.alerts[team_name] = {
                                "status": "High" if len(missing) > 1 else "Warning",
                                "reason": f"ABSENTS: {reason}",
                                "type": "Injury/Suspension",
                                "last_update": datetime.now().isoformat()
                            }

                # 3. Intercept TEAM NEWS / INCIDENTS
                elif "team-news" in url or "incidents" in url:
                    try:
                        data = await response.json()
                        # Simple heuristic: look for 'missing' or 'injured' keywords in description if it's text, 
                        # or parse list if it's a structured news object.
                        news_list = data if isinstance(data, list) else data.get("teamNews", [])
                        m_id = url.split("/")[-2]
                        match = self.match_data.get(m_id, {"home": "Unknown", "away": "Unknown"})
                        
                        for item in news_list:
                            if isinstance(item, dict):
                                desc = item.get("description", "")
                                if any(k in desc.lower() for k in ["absent", "injured", "out", "suspension", "blessé"]):
                                    # Identify which team (fuzzy match)
                                    target_team = match["home"] if match["home"].lower() in desc.lower() else match["away"]
                                    if target_team != "Unknown":
                                        print(f"[ALERT] News for {target_team}: {desc[:50]}...")
                                        self.alerts[target_team] = {
                                            "status": "Warning",
                                            "reason": desc,
                                            "type": "News",
                                            "last_update": datetime.now().isoformat()
                                        }
                    except: pass

                self._save_alerts()

                self._save_alerts()
        except Exception as e:
            # print(f"[DEBUG] Error parsing {url}: {e}")
            pass

    def _save_alerts(self):
        try:
            with open(ALERTS_FILE, "w") as f:
                json.dump(self.alerts, f, indent=4)
        except Exception as e:
            print(f"Error saving alerts: {e}")

    async def start(self):
        while True:
            try:
                print(f"[GLOBAL] [{datetime.now().strftime('%H:%M:%S')}] Starting SofaScore monitor session...")
                self.is_running = True
                
                async with async_playwright() as p:
                    browser = await p.chromium.launch(headless=True)
                    context = await browser.new_context(user_agent=random.choice(USER_AGENTS))
                    
                    page = await context.new_page()
                    await Stealth().apply_stealth_async(page)
                    page.on("response", self.handle_response)

                    # Initial load
                    for target in [FOOTBALL_LIVE_URL, BASKETBALL_LIVE_URL]:
                        print(f"[GLOBAL] Monitoring: {target}")
                        try:
                            await page.goto(target, wait_until="domcontentloaded", timeout=60000)
                            await asyncio.sleep(5)
                        except Exception as e:
                            print(f"[GLOBAL] Navigation error to {target}: {e}")
                    
                    # Maintenance loop
                    while self.is_running:
                        for target in [FOOTBALL_LIVE_URL, BASKETBALL_LIVE_URL]:
                            try:
                                await page.goto(target, timeout=60000)
                                # Scroll to trigger lazy loading of API calls
                                for _ in range(3):
                                    await page.mouse.wheel(0, 2000)
                                    await asyncio.sleep(2)
                                
                                # Random wait between refreshes
                                wait_time = random.uniform(45, 90)
                                print(f"[GLOBAL] Sleeping {int(wait_time)}s before next poll...")
                                await asyncio.sleep(wait_time)
                            except Exception as e:
                                print(f"[GLOBAL] Loop error: {e}")
                                break # Break inner loop to restart browser
            except Exception as e:
                print(f"[GLOBAL] CRITICAL CRASH: {e}. Restarting in 10s...")
                await asyncio.sleep(10)

if __name__ == "__main__":
    monitor = Globalmonitor()
    try:
        asyncio.run(monitor.start())
    except KeyboardInterrupt:
        print("[GLOBAL] Stopped by user.")
    except Exception as e:
        print(f"[GLOBAL] Fatal error: {e}")
