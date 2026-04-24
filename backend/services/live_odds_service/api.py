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

# Points to the absolute location of the elite_odds_api cache
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
CACHE_FILE = os.path.join(BASE_DIR, "elite_odds_api", "live_cache.json")

def load_live_data():
    if not os.path.exists(CACHE_FILE):
        print(f"[WARN] Cache file not found at {CACHE_FILE}")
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
async def get_match_odds(match_id: str):
    data = load_live_data()
    match = data["matches"].get(match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found in live cache")
    return match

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
        for side in ["home", "away", "draw"]:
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

@app.get("/alpha/metrics/{match_id}")
async def get_alpha_metrics(match_id: str):
    """Fetch the Z-Score and Velocity metrics for a match."""
    data = load_live_data()
    match = data["matches"].get(match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    return match.get("alpha_metrics", {})

@app.get("/alpha/steamers")
async def get_alpha_steamers(z_threshold: float = -2.5):
    """
    Alpha-Predator Detection: Returns moves exceeding statistical Z-Score threshold.
    """
    data = load_live_data()
    alpha_steamers = []
    
    for m_id, m_data in data["matches"].items():
        metrics = m_data.get("alpha_metrics", {})
        for side, m in metrics.items():
            if m.get("z_score", 0) <= z_threshold:
                alpha_steamers.append({
                    "match_id": m_id,
                    "side": side,
                    "z_score": m["z_score"],
                    "velocity": m["velocity_pct"],
                    "current_odd": m_data["latest"].get(side)
                })
                
    return {
        "count": len(alpha_steamers),
        "alpha_steamers": sorted(alpha_steamers, key=lambda x: x["z_score"])
    }

if __name__ == "__main__":
    # Start on Port 8001 to avoid conflict with main backend (8000)
    uvicorn.run(app, host="0.0.0.0", port=8001)
