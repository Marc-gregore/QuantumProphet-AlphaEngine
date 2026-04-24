import sys
import os

# Base directory
base_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(base_dir)

import numpy as np
from ai_tools import monte_carlo

def test_consistency():
    print("Testing Monte Carlo Consistency Fix...")
    
    # Mock high xG for home team but we want to simulate a case where 
    # the mode score might be a draw if variance is high, 
    # but our new logic allows picking the correct categorical score.
    xg_h = 2.5
    xg_a = 0.5
    
    res = monte_carlo.run_monte_carlo_simulation(xg_home=xg_h, xg_away=xg_a)
    
    print(f"Probabilities: {res['1x2']}")
    print(f"Global Mode Score: {res['predicted_score']}")
    print(f"Scores by Outcome: {res['scores_by_outcome']}")
    
    # Assertions
    assert "home" in res["scores_by_outcome"]
    assert "draw" in res["scores_by_outcome"]
    assert "away" in res["scores_by_outcome"]
    
    # Check if home score actually shows a home win
    h_score = res["scores_by_outcome"]["home"]
    goals = [int(x) for x in h_score.split("-")]
    assert goals[0] > goals[1], f"Home score {h_score} should be a win"
    
    print("\nSUCCESS: Categorical scores generated correctly.")

if __name__ == "__main__":
    test_consistency()

