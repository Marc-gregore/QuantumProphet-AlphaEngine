import sys
import os
import unittest
from unittest.mock import patch, MagicMock

# Force backend as current dir
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import main

class TestIntegrity(unittest.TestCase):
    @patch('main.get_live_stats')
    @patch('main.fetch_league_standings')
    def test_fallback_neutralization(self, mock_standings, mock_stats):
        # Setup: Return a fallback dict
        mock_stats.return_value = {
            "form": 0.5, "goals_scored": 1.3, "goals_conceded": 1.3, 
            "is_fallback": True, "fallback_reason": "API_LIMIT"
        }
        mock_standings.return_value = []
        
        fixture = {
            "fixture": {"id": 123, "date": "2026-03-18T20:00:00Z"},
            "teams": {"home": {"id": 1, "name": "H"}, "away": {"id": 2, "name": "A"}},
            "league": {"id": 39, "name": "PL", "country": "EN"}
        }
        
        print("Running run_standard_analysis with mocked Fallback input...")
        result = main.run_standard_analysis(fixture)
        
        # Verify
        prob = result.get('proba', {})
        print(f"Probabilities: {prob}")
        
        self.assertTrue(result.get('is_fallback'))
        self.assertEqual(prob.get('home_win'), 0.33)
        self.assertEqual(prob.get('draw'), 0.33)
        self.assertEqual(prob.get('away_win'), 0.34)
        
        print("✅ Backend Probabilities neutralized!")

if __name__ == "__main__":
    unittest.main()

