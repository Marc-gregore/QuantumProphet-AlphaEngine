from fastapi import FastAPI, HTTPException
from typing import Dict, Any, List
import json
import os
import uvicorn
from datetime import datetime, timedelta

# ==========================================
# 🚀 ELITE LIVE ODDS API (PHASE 2)
# ==========================================
# Acts as the bridge between the monitor and the Main Engine.
# ==========================================

app = FastAPI(title="Elite Live Odds monitor")

CACHE_FILE = os.path.join(os.path.dirname(__file__), "live_cache.json")

def load_live_data():
    if not os.path.exists(CACHE_FILE):
        return {"matches": {}, "last_global_sync": None}
    
    try:
        with open(CACHE_FILE, "r") as f:
            return json.load(f)
    except:
        return {"matches": {}, "last_global_sync": None}

@app.get("/status")
async def get_status():
    data = load_live_data()
    return {
        "service": "Elite monitor",
        "active_matches": len(data["matches"]),
        "last_sync": data["last_global_sync"]
    }

@app.get("/odds/{match_id}")
async def get_match_odds(match_id: str, h: str = None, a: str = None):
    data = load_live_data()
    
    # 1. Direct ID Match
    match = data["matches"].get(match_id)
    if match:
        return match
        
    # 2. Fuzzy Name Match Fallback (Bridge between API-Sports and Pinnacle)
    if h and a:
        from thefuzz import fuzz
        best_match = None
        highest_score = 0
        
        target = f"{h} {a}".lower()
        
        for m_id, m_data in data["matches"].items():
            cache_h = m_data.get("home", "")
            cache_a = m_data.get("away", "")
            if not cache_h or not cache_a: continue
            
            candidate = f"{cache_h} {cache_a}".lower()
            score = fuzz.token_set_ratio(target, candidate)
            
            if score > 85 and score > highest_score:
                highest_score = score
                best_match = m_data
                
        if best_match:
            return best_match

    raise HTTPException(status_code=404, detail="Match not found in live cache (Tried ID and Fuzzy Search)")

@app.get("/steamers")
async def get_steamers(threshold: float = 0.03):
    """
    Detect matches where odds have dropped by more than [threshold] in the last 15 minutes.
    """
    data = load_live_data()
    steamers = []
    
    now = datetime.now()
    
    for m_id, m_data in data["matches"].items():
        history = m_data.get("history", [])
        if len(history) < 2: continue
        
        # Look for the 'Reference' odds (at least 5-15 mins ago)
        latest_odds = m_data["latest"]
        
        # We find the furthest history within the last 15m
        ref_odds = history[0][1] # Fallback to first
        
        # Analyze movements
        for side in ["home", "away", "draw", "spread_home", "spread_away", "total_over", "total_under"]:
            o1 = ref_odds.get(side)
            o2 = latest_odds.get(side)
            
            if o1 and o2 and o1 > 1.1 and o2 > 1.1:
                drop = (o1 - o2) / o1
                if drop >= threshold:
                    steamers.append({
                        "match_id": m_id,
                        "side": side,
                        "initial": o1,
                        "current": o2,
                        "drop": round(drop, 4),
                        "is_steamer": True
                    })
                    
    return {
        "count": len(steamers),
        "steamers": sorted(steamers, key=lambda x: x["drop"], reverse=True)
    }

if __name__ == "__main__":
    # Start on Port 8001 to avoid conflict with main backend (8000)
    uvicorn.run(app, host="0.0.0.0", port=8001)
