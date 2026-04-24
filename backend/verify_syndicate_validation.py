import sys
import os

# Add current dir to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Mock DATA_STORE and other globals
DATA_STORE = {
    "analyzed_cache": {
        "test_match_1": {
            "proba": {"home_win": 0.65, "draw": 0.20, "away_win": 0.15},
            "recommended_side": {"label": "Domicile (PSG)", "edge": 0.08},
            "ssi_score": 88
        },
        "test_match_trap": {
            "proba": {"home_win": 0.25, "draw": 0.30, "away_win": 0.45},
            "recommended_side": {"label": "Extérieur (Marseille)", "edge": 0.05},
            "ssi_score": 75
        }
    }
}

def simulate_validation(match_id, side):
    print(f"\n🔍 Testing Validation for {match_id} on side: {side}")
    
    cached_analysis = DATA_STORE["analyzed_cache"].get(match_id)
    ai_consensus = False
    
    if cached_analysis:
        ai_proba = 0
        ai_edge = 0
        
        if "Home" in side:
            ai_proba = cached_analysis.get("proba", {}).get("home_win", 0)
            ai_edge = cached_analysis.get("recommended_side", {}).get("edge", 0) if "Domicile" in cached_analysis.get("recommended_side", {}).get("label", "") else -0.1
        elif "Away" in side:
            ai_proba = cached_analysis.get("proba", {}).get("away_win", 0)
            ai_edge = cached_analysis.get("recommended_side", {}).get("edge", 0) if "Extérieur" in cached_analysis.get("recommended_side", {}).get("label", "") else -0.1
        
        # Consensus Threshold: AI Probability > 45% AND (AI Edge > 2% OR AI is the Top Pick)
        is_top_pick = ai_proba > max(cached_analysis.get("proba", {}).values()) * 0.95
        if ai_proba > 0.45 and (ai_edge > 0.02 or is_top_pick):
            ai_consensus = True
            
    if ai_consensus:
        print(f"✅ [SUCCESS] AI Consensus REACHED for {match_id}. Triggering High-Confidence Alert.")
    else:
        print(f"⚠️ [WARNING] AI Consensus FAILED for {match_id}. Triggering Standard Syndicate Move (Potential Trap).")

if __name__ == "__main__":
    # Case 1: AI confirms volume
    simulate_validation("test_match_1", "PSG (Home)")
    
    # Case 2: AI disagrees (Trap)
    simulate_validation("test_match_trap", "Santos (Home)") # AI says Marseille (Away) has value
    
    # Case 3: No analysis
    simulate_validation("unknown_match", "Team X (Home)")

