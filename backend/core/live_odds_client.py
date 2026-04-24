import httpx
import asyncio
from typing import Dict, Any, List, Optional
import os

# ==========================================
# 📡 ELITE LIVE ODDS CLIENT (PHASE 3)
# ==========================================
# Used by the main Strategy Engine to query Port 8001.
# ==========================================

class LiveOddsClient:
    def __init__(self, base_url: str = "http://localhost:8001"):
        self.base_url = base_url
        self.timeout = httpx.Timeout(2.0, connect=5.0)

    async def get_steamers(self, threshold: float = 0.03) -> List[Dict[str, Any]]:
        """Fetch all active significant market movements."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                r = await client.get(f"{self.base_url}/steamers?threshold={threshold}")
                if r.status_code == 200:
                    return r.json().get("steamers", [])
                return []
            except Exception:
                return []

    async def get_match_history(self, match_id: str, h: str = None, a: str = None) -> Optional[Dict[str, Any]]:
        """Fetch real-time odds history for a specific match with fuzzy fallback."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                params = {"h": h, "a": a} if h and a else {}
                r = await client.get(f"{self.base_url}/odds/{match_id}", params=params)
                if r.status_code == 200:
                    return r.json()
                return None
            except Exception:
                return None

    def get_match_history_sync(self, match_id: str, h: str = None, a: str = None) -> Optional[Dict[str, Any]]:
        """Synchronous wrapper with fuzzy lookup support."""
        try:
            params = {"h": h, "a": a} if h and a else {}
            with httpx.Client(timeout=self.timeout) as client:
                r = client.get(f"{self.base_url}/odds/{match_id}", params=params)
                if r.status_code == 200:
                    return r.json()
                return None
        except Exception:
            return None

# Global instance for easier import
live_odds_client = LiveOddsClient()
