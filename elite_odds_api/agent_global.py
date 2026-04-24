import asyncio
import json
import os
import random
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from playwright.async_api import async_playwright
from playwright_stealth import Stealth
import sys

# Injection des chemins pour accès aux outils AI
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "backend"))
from ai_tools.proxy_manager import proxy_manager

logger = logging.getLogger(__name__)

class agentGlobal:
    """
    agent monitor V2: Multi-regional monitoring to detect Early Drops and Geographic Deltas.
    Focuses on stealth and geographic distribution.
    """
    def __init__(self):
        self.regions = ["UK", "Asia", "US", "EU"]
        self.snapshots = {} # { "match_id": { "UK": 1.95, "Asia": 2.01, ... } }
        self.is_running = False
        
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
        ]

    async def regional_probe(self, region: str, browser_context):
        """Monitors a specific region for odds movements."""
        proxy = proxy_manager.get_proxy(region=region)
        page = await browser_context.new_page()
        await Stealth().apply_stealth_async(page)
        
        # Set a realistic human-like viewport
        await page.set_viewport_size({"width": 1920, "height": 1080})
        
        try:
            # Simulation de navigation furtive sur Pinnacle ou SofaScore
            target_url = "https://www.sofascore.com" # Exemple pour le monitor de news
            logger.info(f"[agent] Probe {region} starting on {target_url} via {proxy['http'] if proxy else 'Direct'}")
            
            await page.goto(target_url, wait_until="networkidle", timeout=60000)
            
            # Mimic human behavior: occasional scroll
            await asyncio.sleep(random.uniform(2, 5))
            await page.mouse.wheel(0, random.randint(300, 800))
            
            # Logic for regional odds extraction would go here
            # For now, we confirm the monitor is active and stealthy
            logger.info(f"[agent] Probe {region} successful. Reporting stealth status: OK.")
            
        except Exception as e:
            logger.error(f"[agent] Probe {region} failed: {e}")
            if proxy: proxy_manager.report_status(proxy["http"], False)
        finally:
            await page.close()

    async def run(self):
        self.is_running = True
        logger.info("[agent] agent monitor V2 Activated.")
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            
            while self.is_running:
                tasks = []
                for region in self.regions:
                    # Create a unique context per region to avoid shared cookies/fingerprints
                    context = await browser.new_context(
                        user_agent=random.choice(self.user_agents),
                        proxy=proxy_manager.get_proxy(region=region)
                    )
                    tasks.append(self.regional_probe(region, context))
                
                # Execute probes in parallel
                await asyncio.gather(*tasks)
                
                # Wait for next cycle (variable to stay stealthy)
                wait_time = random.randint(180, 420) # 3 to 7 minutes
                logger.info(f"[agent] Cycle complete. Next sync in {wait_time}s.")
                await asyncio.sleep(wait_time)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    agent = agentGlobal()
    asyncio.run(agent.run())
