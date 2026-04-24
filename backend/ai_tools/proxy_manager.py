import os
import requests
import json
import time
import random
import logging
import threading
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class ProxyManager:
    """
    Unified Proxy & Anti-Ban System (Singleton).
    Handles geographic distribution, health checks, and stealth patterns.
    """
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(ProxyManager, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self):
        if self._initialized: return
        self.proxies: List[Dict[str, Any]] = [] # [{"url": "...", "geo": "UK", "latency": 0.5, "fails": 0}]
        self.geo_cache: Dict[str, str] = {} # IP -> CountryCode
        self.last_fetch = datetime.min
        self.lock = threading.Lock()
        
        # Sources
        self.free_sources = [
            "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
            "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt"
        ]
        
        # Professional Tier (from .env)
        self.premium_proxies = os.getenv("PROXIES", "").split(",") if os.getenv("PROXIES") else []
        self.premium_proxies = [p.strip() for p in self.premium_proxies if p.strip()]

        self._initialized = True
        logger.info("[PROXY] ProxyManager Initialized.")

    def _get_geo_location(self, proxy_url: str) -> str:
        """Identify proxy region via IP-API."""
        ip_part = proxy_url.split("//")[-1].split(":")[0]
        if ip_part in self.geo_cache:
            return self.geo_cache[ip_part]
        
        try:
            # Use a direct fetch (careful with rate limits on ip-api)
            # For free list, we might only check a sample or use a pre-tagged list
            # Here we default to 'Unknown' and will tag 'Active' proxies later
            return "Unknown"
        except:
            return "Unknown"

    def fetch_proxies(self, force=False):
        """Refreshes the internal proxy pool."""
        if not force and datetime.now() - self.last_fetch < timedelta(hours=1):
            return

        logger.info("[PROXY] Refreshing free proxy lists...")
        new_list = []
        
        # Load Premium first
        for p in self.premium_proxies:
            new_list.append({"url": p, "geo": "Premium", "latency": 0, "fails": 0, "type": "premium"})

        # Load Free
        for source in self.free_sources:
            try:
                r = requests.get(source, timeout=10)
                if r.status_code == 200:
                    lines = r.text.split("\n")
                    for line in lines[:200]: # Limit to top 200 per source
                        line = line.strip()
                        if line and ":" in line:
                            url = f"http://{line}" if not line.startswith("http") else line
                            new_list.append({"url": url, "geo": "Unknown", "latency": 0, "fails": 0, "type": "free"})
            except Exception as e:
                logger.error(f"[PROXY] Source {source} failed: {e}")

        with self.lock:
            # Keep existing successful proxies, merge with new
            successful = [p for p in self.proxies if p["fails"] == 0]
            self.proxies = successful + new_list[:500]
            self.last_fetch = datetime.now()
            
        logger.info(f"[PROXY] Pool refreshed: {len(self.proxies)} proxies available.")

    def get_proxy(self, region: Optional[str] = None) -> Optional[Dict[str, str]]:
        """Returns a requests-compatible proxy dict {http, https}."""
        if not self.proxies or (datetime.now() - self.last_fetch > timedelta(hours=2)):
            self.fetch_proxies()

        with self.lock:
            candidates = self.proxies
            if region:
                candidates = [p for p in self.proxies if p["geo"] == region or p["type"] == "premium"]
            
            if not candidates:
                candidates = self.proxies

            if not candidates: return None
            
            # Weighted random based on failures (simpler than full ranking for now)
            # Pick from the top 50 healthiest
            candidates = sorted(candidates, key=lambda x: x["fails"])[:50]
            chosen = random.choice(candidates)
            
            return {
                "http": chosen["url"],
                "https": chosen["url"]
            }

    def report_status(self, proxy_url: str, success: bool):
        """Logs proxy performance to refine the pool."""
        with self.lock:
            for p in self.proxies:
                if p["url"] == proxy_url:
                    if success:
                        p["fails"] = 0
                    else:
                        p["fails"] += 1
                        if p["fails"] > 3 and p["type"] == "free":
                            self.proxies.remove(p)
                            logger.info(f"[PROXY] Ejected dead proxy: {proxy_url}")
                    break

# Singleton instance
proxy_manager = ProxyManager()
proxy_manager.fetch_proxies() # Initial fetch
