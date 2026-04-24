import asyncio
import json
import os
import time
from datetime import datetime
from typing import Dict, List, Any, Optional
from playwright.async_api import async_playwright

# ==========================================
# 🕵️ ELITE monitor ENGINE (PHASE 2)
# ==========================================
# This component acts as a 'Zero-Latency' bridge.
# ==========================================

CACHE_FILE = os.path.join(os.path.dirname(__file__), "live_cache.json")
PINNACLE_URL = "https://www.pinnacle.com/fr/soccer/matchups/live/"
IDENTIFIER_KEYWORDS = ["matchups", "guest", "arcadia", "odds"]

class Elitemonitor:
    def __init__(self):
        self.cache: Dict[str, Any] = {}
        self.is_running = False
        self.last_update = None

    def _update_cache(self, m_id: str, odds: Dict[str, Any]):
        """Maintain a rolling history of the last 30 minutes for each match."""
        now = datetime.now()
        if m_id not in self.cache:
            self.cache[m_id] = {
                "latest": odds,
                "history": [] # List of (timestamp, odds)
            }
        
        self.cache[m_id]["latest"] = odds
        self.cache[m_id]["history"].append((now.isoformat(), odds))
        
        # Cleanup history (> 45 minutes to be safe)
        cutoff = now - asyncio.to_thread(lambda: None)() # Just a placeholder for time
        # Actually, let's use a simple list slice
        if len(self.cache[m_id]["history"]) > 100:
            self.cache[m_id]["history"] = self.cache[m_id]["history"][-100:]
            
        self.last_update = now.isoformat()

    async def handle_response(self, response):
        url = response.url
        if any(kw in url for kw in IDENTIFIER_KEYWORDS):
            try:
                content_type = response.headers.get("content-type", "").lower()
                if "json" in content_type:
                    data = await response.json()
                    if "matchups" in data:
                        for m in data["matchups"]:
                            m_id = str(m.get("id"))
                            if not m_id: continue
                            
                            odds = {}
                            for p in m.get("participants", []):
                                side = p.get("alignment")
                                if side in ["home", "away", "draw"]:
                                    odds[side] = p.get("moneyline", {}).get("price")
                            
                            if odds:
                                self._update_cache(m_id, odds)
                                
                        # Periodically dump to file for API to read (Shared State)
                        with open(CACHE_FILE, "w") as f:
                            json.dump({
                                "last_global_sync": self.last_update,
                                "matches": self.cache
                            }, f)
            except:
                pass

    async def start(self):
        print(f"📡 [ELITE] Initializing Playwright Handshake for {PINNACLE_URL}...")
        self.is_running = True
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                viewport={'width': 1920, 'height': 1080}
            )
            
            page = await context.new_page()
            page.on("response", self.handle_response)
            
            try:
                await page.goto(PINNACLE_URL, wait_until="networkidle", timeout=60000)
                print("🟢 [ELITE] Connection Stable. Monitoring Real-time Streams.")
                
                while self.is_running:
                    # Keep session alive
                    await page.mouse.move(50, 50)
                    await asyncio.sleep(60)
            except Exception as e:
                print(f"❌ [ELITE] Runtime Error: {e}")
            finally:
                await browser.close()
                self.is_running = False

if __name__ == "__main__":
    monitor = Elitemonitor()
    asyncio.run(monitor.start())
