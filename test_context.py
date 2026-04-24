import sys
import os

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), 'backend'))

from strategy_engine import strategy_engine
from syndicate_context import syndicate_context

def test_context_integration():
    print("--- Testing Syndicate Context Integration ---")
    
    # 1. Test 'Critical' Alert (Atlético Tucuman)
    match_critical = {
        "id": "test_1",
        "home_team": "Atlético Tucuman",
        "away_team": "Rosario Central",
        "proba": {"home_win": 0.50, "draw": 0.25, "away_win": 0.25},
        "odds": {"home_win": 2.10, "draw": 3.0, "away_win": 3.0},
        "ssi_score": 80
    }
    
    # Base confidence without context bonus would be:
    # SSI*0.4 + Prob*100*0.6 = 80*0.4 + 50*0.6 = 32 + 30 = 62
    # With Critical bonus (+30) -> 92
    
    res = strategy_engine.get_syndicate_evaluation(match_critical)
    print(f"Match: {res['match']}")
    print(f"Status: {res['context']['status']}")
    print(f"Reason: {res['context']['reason']}")
    print(f"Confidence: {res['confidence']} (Expected ~92)")
    print(f"Decision: {res['decision']}")
    
    # 2. Test 'Value_Trap' (Gimnasia Mendoza)
    match_trap = {
        "id": "test_2",
        "home_team": "Gimnasia Mendoza",
        "away_team": "Almirante Brown",
        "proba": {"home_win": 0.80, "draw": 0.10, "away_win": 0.10},
        "odds": {"home_win": 1.32, "draw": 5.0, "away_win": 5.0},
        "ssi_score": 90
    }
    # ev = 0.8 * 1.32 - 1 = 1.056 - 1 = 0.056 (Edge detected but context is Value_Trap)
    
    res_trap = strategy_engine.get_syndicate_evaluation(match_trap)
    print(f"\nMatch: {res_trap['match']}")
    print(f"Status: {res_trap['context']['status']}")
    print(f"Decision: {res_trap['decision']} (Expected NO BET - Contextual Veto)")

    # 3. Test Automatic Value Trap (Tiny odds, massive edge)
    match_auto_trap = {
        "id": "test_3",
        "home_team": "Normal Team",
        "away_team": "Other Team",
        "proba": {"home_win": 0.90, "draw": 0.05, "away_win": 0.05},
        "odds": {"home_win": 1.25, "draw": 10.0, "away_win": 10.0},
        "ssi_score": 90
    }
    # Edge is 0.9*1.25 - 1 = 1.125 - 1 = 0.125 (12.5% edge but odds < 1.35)
    
    res_auto = strategy_engine.get_syndicate_evaluation(match_auto_trap)
    print(f"\nMatch: {res_auto['match']}")
    print(f"Decision: {res_auto['decision']} (Expected NO BET - Value Trap: Odds too low)")

if __name__ == "__main__":
    test_context_integration()
