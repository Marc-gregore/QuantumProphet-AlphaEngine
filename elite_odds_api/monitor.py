import asyncio
import json
import os
import time
import random
import numpy as np
from datetime import datetime
from typing import Dict, Any, List, Optional
from playwright.async_api import async_playwright
from playwright_stealth import Stealth
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# ==========================================
# 🕵️ ELITE monitor ENGINE (PHASE 2)
# ==========================================

# Use .env or fallback to generic for safety
PINNACLE_URL = os.getenv("ELITE_monitor_URL", (
    "https://www.pinnacle.com/fr/soccer/uefa-champions-league/matchups/,"
    "https://www.pinnacle.com/fr/soccer/england-premier-league/matchups/,"
    "https://www.pinnacle.com/fr/soccer/spain-la-liga/matchups/,"
    "https://www.pinnacle.com/fr/soccer/italy-serie-a/matchups/,"
    "https://www.pinnacle.com/fr/soccer/germany-bundesliga/matchups/,"
    "https://www.pinnacle.com/fr/soccer/france-ligue-1/matchups/"
))
IDENTIFIER_KEYWORDS = os.getenv("ELITE_KEYWORDS", "matchups,guest,arcadia,odds").split(",")
CACHE_FILE = os.path.join(os.path.dirname(__file__), "live_cache.json")

# ==========================================
# 🛡️ STEALTH CONFIGURATIONS 
# ==========================================
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/122.0.0.0 Safari/537.36"
]

class Elitemonitor:
    def __init__(self):
        self.cache: Dict[str, Any] = {}
        self.is_running = False
        self.last_update = None

    def _calculate_z_velocity(self, history: List[float]) -> Dict[str, float]:
        """
        Calculate Z-Score on the Log-Loi of odds to normalize variations.
        Log-Loi: ln(Odds - 1)
        """
        if len(history) < 5:
            return {"z_score": 0.0, "velocity_pct": 0.0}
        
        # Convert to Log-Odds
        try:
            log_vals = [np.log(max(val - 1, 0.001)) for val in history]
            
            # Use rolling window stats
            mean = np.mean(log_vals[:-1])
            std = np.std(log_vals[:-1])
            current = log_vals[-1]
            
            z_score = 0.0
            if std > 0.0001:
                z_score = (current - mean) / std
            
            # Velocity: Percentage drop in raw odds over the window
            first_raw = history[0]
            last_raw = history[-1]
            velocity_pct = (first_raw - last_raw) / first_raw if first_raw > 0 else 0.0
            
            return {
                "z_score": round(z_score, 3),
                "velocity_pct": round(velocity_pct * 100, 2)
            }
        except:
            return {"z_score": 0.0, "velocity_pct": 0.0}

    def _update_cache(self, m_id: str, odds: Dict[str, Any]):
        """Maintain a rolling history and calculate Alpha-Predator metrics."""
        now = datetime.now()
        if m_id not in self.cache:
            self.cache[m_id] = {
                "latest": {},
                "history": {},        # Separate lists per odd type: {"over": [...], "home": [...]}
                "alpha_metrics": {}   # Z-Scores and Velocity
            }
        
        updated_metrics = False
        for key, val in odds.items():
            if key not in self.cache[m_id]["history"]:
                self.cache[m_id]["history"][key] = []
            
            # Don't add duplicate concurrent values to history to avoid variance issues
            if not self.cache[m_id]["history"][key] or self.cache[m_id]["history"][key][-1] != val:
                self.cache[m_id]["history"][key].append(val)
                # Keep last 50 updates per key
                if len(self.cache[m_id]["history"][key]) > 50:
                    self.cache[m_id]["history"][key] = self.cache[m_id]["history"][key][-50:]
                
                # Update metrics for this key
                metrics = self._calculate_z_velocity(self.cache[m_id]["history"][key])
                self.cache[m_id]["alpha_metrics"][key] = metrics
                updated_metrics = True

        self.cache[m_id]["latest"].update(odds)
        self.last_update = now.isoformat()

    def _to_decimal(self, us_odds):
        try:
            val = int(us_odds)
            if val > 0: return round((val / 100) + 1, 3)
            elif val < 0: return round((100 / abs(val)) + 1, 3)
            return 1.0
        except: return 1.0

    async def handle_response(self, response):
        url = response.url
        try:
            content_type = response.headers.get("content-type", "").lower()
            if "json" in content_type:
                # 1. Intercept MATCHUPS (Team Names Mapping)
                if "matchups" in url:
                    data = await response.json()
                    # Typical Pinnacle matchups response format
                    matchups = data if isinstance(data, list) else data.get("matchups", [])
                    for m in matchups:
                        m_id = str(m.get("id"))
                        h = m.get("home")
                        a = m.get("away")
                        if m_id and h and a:
                            if m_id not in self.cache:
                                self.cache[m_id] = {"latest": {}, "history": {}, "alpha_metrics": {}}
                            self.cache[m_id]["home"] = h
                            self.cache[m_id]["away"] = a
                            print(f"[ELITE] Mapping MatchupID {m_id} -> {h} vs {a}")

                # 2. Intercept MARKETS (Odds/Prices)
                elif "markets" in url and "straight" in url:
                    data = await response.json()
                    # Pinnacle v2 API retourne une liste d'objets Market
                    if isinstance(data, list):
                        updated_count = 0
                        for mk in data:
                            mk_type = mk.get("type")
                            # Ne retenir que le full match (Period 0) et exclure les lignes alternatives
                            if mk_type in ["moneyline", "spread", "total"] and mk.get("period") == 0 and not mk.get("isAlternate", False):
                                m_id = str(mk.get("matchupId"))
                                if not m_id: continue
                                
                                odds = {}
                                for price_block in mk.get("prices", []):
                                    side = price_block.get("designation")
                                    raw_price = price_block.get("price")
                                    if not raw_price: continue
                                    
                                    dec_price = self._to_decimal(raw_price)
                                    
                                    if mk_type == "moneyline" and side in ["home", "away", "draw"]:
                                        odds[side] = dec_price
                                    elif mk_type == "spread" and side in ["home", "away"]:
                                        odds[f"spread_{side}"] = dec_price
                                    elif mk_type == "total" and side in ["over", "under"]:
                                        odds[f"total_{side}"] = dec_price
                                
                                if odds:
                                    self._update_cache(m_id, odds)
                                    updated_count += 1
                                    
                        if updated_count > 0:
                            # Periodically dump to file for API to read (Shared State)
                            with open(CACHE_FILE, "w") as f:
                                json.dump({
                                    "last_global_sync": self.last_update,
                                    "matches": self.cache
                                }, f)
                            
                            # Masked log output for security
                            print(f"[OK] [SNIPER] Sync complete. {len(self.cache)} matches tracked (Updated {updated_count}).")
        except Exception as e:
            pass

    async def start(self):
        print(f"[ELITE] Initializing Playwright Handshake for {PINNACLE_URL}...")
        self.is_running = True
        
        proxy_server = os.getenv("ELITE_PROXY_SERVER")
        proxy_username = os.getenv("ELITE_PROXY_USERNAME")
        proxy_password = os.getenv("ELITE_PROXY_PASSWORD")
        
        # Emulation settings from .env (Forcing Location / Timezone)
        target_locale = os.getenv("ELITE_LOCALE", "fr-FR")
        target_timezone = os.getenv("ELITE_TIMEZONE", "Europe/Paris")
        
        proxy_config = None
        if proxy_server:
            proxy_config = {"server": proxy_server}
            if proxy_username and proxy_password:
                proxy_config["username"] = proxy_username
                proxy_config["password"] = proxy_password
            print(f"[ELITE] Proxy Enabled: {proxy_server}")
        else:
            print("[ELITE] Pas de proxy détecté. Utilisation de la connexion native avec Stealth...")

        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                proxy=proxy_config,
                args=["--disable-blink-features=AutomationControlled"]
            )
            
            # Select random user-agent
            user_agent = random.choice(USER_AGENTS)
            
            context = await browser.new_context(
                user_agent=user_agent,
                viewport={'width': random.randint(1366, 1920), 'height': random.randint(768, 1080)},
                locale=target_locale,
                timezone_id=target_timezone,
                geolocation={"longitude": 2.3522, "latitude": 48.8566}, # Default Paris Coordinates
                permissions=["geolocation"]
            )
            
            urls = [u.strip() for u in PINNACLE_URL.split(",")]
            pages = []
            
            try:
                for url in urls:
                    page = await context.new_page()
                    # 🛡️ Inject Playwright Stealth layer
                    await Stealth().apply_stealth_async(page)
                    page.on("response", self.handle_response)
                    
                    # Random delay before initial navigation
                    await asyncio.sleep(random.uniform(0.5, 2.0))
                    print(f"[ELITE] Navigation vers: {url}")
                    await page.goto(url, wait_until="domcontentloaded", timeout=60000)
                    pages.append(page)
                    
                print(f"[ELITE] Connection Stable (TZ: {target_timezone}). Monitoring {len(pages)} Streams (Live & Pre-match).")
                
                time_elapsed = 0
                while self.is_running:
                    # Human-like session keeping & Lazy-load triggering
                    for page in pages:
                        try:
                            # Move to center of page to ensure scroll hits the main content and not the sidebar!
                            viewport = page.viewport_size
                            if viewport:
                                move_x = random.randint(viewport["width"] // 3, viewport["width"] // 2)
                                move_y = random.randint(viewport["height"] // 3, viewport["height"] // 2)
                                await page.mouse.move(move_x, move_y)
                            
                            # Scroll massif pour forcer le chargement infini (lazy loading Pinnacle)
                            # On scrolle de plusieurs "écrans" vers le bas
                            for _ in range(4):
                                await page.mouse.wheel(0, 2000)
                                await asyncio.sleep(0.5)
                            
                            # Parfois on remonte un peu pour paraître humain et re-déclencher des vues
                            if random.random() > 0.7:
                                await page.mouse.wheel(0, -3000)
                                
                        except: pass
                        
                    random_delay = random.uniform(8.0, 15.0)
                    await asyncio.sleep(random_delay)
                    time_elapsed += random_delay
                    
                    # Recharge toutes les pages environ toutes les 5 minutes (300 sec)
                    if time_elapsed > 300:
                        print("[ELITE] 5-Minute Cycle Reached. Reloading contexts...")
                        for page in pages:
                            try:
                                await page.reload(wait_until="domcontentloaded", timeout=60000)
                            except: pass
                        time_elapsed = 0
            except KeyboardInterrupt:
                print("[ELITE] Interruption clavier (Ctrl+C). Arrêt du monitor en douceur...")
            except Exception as e:
                print(f"[ELITE] Runtime Error: {e}")
            finally:
                try:
                    await browser.close()
                except:
                    pass
                self.is_running = False

if __name__ == "__main__":
    monitor = Elitemonitor()
    asyncio.run(monitor.start())
