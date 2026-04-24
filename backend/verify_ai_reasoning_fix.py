import sys
import os
import unittest
from unittest.mock import MagicMock, patch

# Add the project directory to sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import main

class TestAIReasoningFix(unittest.TestCase):
    def setUp(self):
        # Mocking external dependencies
        main.telegram_alerts = MagicMock()
        main.execution_engine = MagicMock()
        main.save_prediction_to_history = MagicMock()
        main.DATA_STORE = {
            "steamer_cache": {},
            "analyzed_cache": {},
            "progress": {"analyzed": 0}
        }
        main.SENT_VALUE_ALERTS = set()

    def test_analyze_match_with_fixed_structure(self):
        """Test that analyze_match works with the new standardized structure."""
        fixture = {"fixture": {"id": 12345, "date": "2026-03-20T20:00:00Z"}, "teams": {"home": {"name": "Home"}, "away": {"name": "Away"}}}
        odds = {"home_win": 1.5}
        
        # Mocking run_standard_analysis to return the new structure
        mock_result = {
            "id": "12345",
            "match_info": {"id": "12345"},
            "ai_consensus": {"ai_reasoning": ["Think 1"]},
            "ai_reasoning": ["Think 1"], # Standardized root
            "proba": {"home_win": 0.6, "draw": 0.2, "away_win": 0.2},
            "odds": {"home_win": 1.5},
            "predicted_score": {"full_time": "2-1"},
            "recommended_side": {"label": "Domicile", "edge": 0.1},
            "ssi_score": 88,
            "monte_carlo": {}
        }
        
        with patch('main.run_standard_analysis', return_value=mock_result):
            # Should not raise KeyError
            try:
                main.analyze_match(fixture, odds)
                print("OK Successfully analyzed match with fixed structure.")
            except KeyError as e:
                self.fail(f"KeyError raised: {e}")

    def test_analyze_match_with_old_structure(self):
        """Test that analyze_match does NOT crash even if ai_reasoning is missing at root (defensive check)."""
        fixture = {"fixture": {"id": 67890, "date": "2026-03-20T20:00:00Z"}, "teams": {"home": {"name": "Home"}, "away": {"name": "Away"}}}
        odds = {"home_win": 1.5}
        
        # Mocking run_standard_analysis to return the OLD structure (missing root ai_reasoning)
        mock_result = {
            "id": "67890",
            "match_info": {"id": "67890"},
            "ai_consensus": {"ai_reasoning": ["Think 1"]},
            # "ai_reasoning": ["Think 1"], # MISSING HERE
            "proba": {"home_win": 0.6, "draw": 0.2, "away_win": 0.2},
            "odds": {"home_win": 1.5},
            "predicted_score": {"full_time": "2-1"},
            "recommended_side": {"label": "Domicile", "edge": 0.1},
            "ssi_score": 88,
            "monte_carlo": {}
        }
        
        with patch('main.run_standard_analysis', return_value=mock_result):
            # Should not raise KeyError because of .get("ai_reasoning", [])
            try:
                main.analyze_match(fixture, odds)
                print("✅ Successfully handled old structure without crashing.")
            except KeyError as e:
                self.fail(f"KeyError raised: {e}")

if __name__ == '__main__':
    unittest.main()
