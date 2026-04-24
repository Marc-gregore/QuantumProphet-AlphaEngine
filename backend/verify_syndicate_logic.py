import os
import sys

# Add parent dir to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from strategy_engine import strategy_engine
    print("✅ strategy_engine imported successfully.")
except Exception as e:
    print(f"❌ Error importing strategy_engine: {e}")
    sys.exit(1)

def test_efficient_market():
    print("\n--- Testing Efficient Market (User Scenario) ---")
    mock_match = {
        "home_team": "Team A",
        "away_team": "Team B",
        "proba": {
            "home_win": 0.291,
            "draw": 0.249,
            "away_win": 0.460
        },
        "odds": {
            "home_win": 3.32,
            "draw": 3.89,
            "away_win": 2.10
        },
        "over25": 0.621,
        "ssi_score": 75,
        "league_name": "Premier League"
    }
    # Mock Over 2.5 odds as well
    mock_match["odds"]["over25"] = 1.53
    
    report = strategy_engine.get_syndicate_evaluation(mock_match)
    
    print(f"Decision: {report['decision']}")
    print("Reasoning:")
    for r in report["reasoning"]:
        print(f"  - {r}")
    
    # Check formatting of EV reasoning
    ev_reasoning = [r for r in report["reasoning"] if "Highest EV detected" in r][0]
    if "+-" in ev_reasoning:
        print(f"❌ Formatting BUG found: {ev_reasoning}")
    else:
        print(f"✅ Formatting OK: {ev_reasoning}")
        
    # Check for Market Efficiency note
    if any("Market is highly efficient" in r for r in report["reasoning"]):
        print("✅ Market Efficiency note FOUND.")
    else:
        print("❌ Market Efficiency note MISSING.")

if __name__ == "__main__":
    test_efficient_market()

