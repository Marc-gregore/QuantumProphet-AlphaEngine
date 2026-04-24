
import sys
import os
import json

# Add backend to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from main import DATA_STORE, analyze_single_match, to_native



def debug():
    # Mock a match in DATA_STORE
    mock_match = {
        'fixture': {'id': 12345, 'date': '2024-03-20T20:00:00Z'},
        'teams': {
            'home': {'id': 42, 'name': 'Arsenal'},
            'away': {'id': 49, 'name': 'Chelsea'}
        },
        'league': {'id': 39, 'name': 'Premier League', 'country': 'England'},
        '_best_odds': {'Arsenal': 1.8, 'Chelsea': 4.2, 'Draw': 3.6}
    }
    DATA_STORE["matches"] = [mock_match]
    
    fid = "12345"
    print(f"Analyzing mock match: Arsenal vs Chelsea (12345)")
    
    result = analyze_single_match(fid)
    # Filter to interesting fields
    output = {
        "id": result.get("id"),
        "home_team": result.get("home_team"),
        "probabilities": result.get("proba"),
        "prediction": result.get("prediction"), # Check if it exists
        "match_narrative": result.get("match_narrative")[:100] + "..." if result.get("match_narrative") else None
    }
    print(json.dumps(output, indent=2))



if __name__ == "__main__":
    debug()

