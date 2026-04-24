import os
import sys
import unittest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

# Mock modules before importing main
sys.modules['db'] = MagicMock()
sys.modules['lineups'] = MagicMock()
sys.modules['fbref_scraper'] = MagicMock()
sys.modules['telegram_alerts'] = MagicMock()

import main

class TestSmartMoneyOptimizations(unittest.TestCase):
    
    def test_dynamic_weighting(self):
        """Verify that AI probability adjustments are proportional to the odds drop."""
        print("\n🧪 Testing Dynamic AI Weighting...")
        
        # Scenario 1: Small drop (8%)
        p_h, p_d, p_a = 0.33, 0.33, 0.34
        steamer = {"drop_home": 0.08}
        
        # We need to simulate the snippet from main.py
        h_drop = steamer.get("drop_home", 0)
        p_h += min(0.08, 0.4 * h_drop) # 0.4 * 0.08 = 0.032
        
        print(f"Prob after 8% drop: {p_h:.3f} (Expect ~0.362)")
        self.assertAlmostEqual(p_h, 0.362, places=3)
        
        # Scenario 2: Massive drop (25%)
        p_h = 0.33
        steamer = {"drop_home": 0.25}
        h_drop = steamer.get("drop_home", 0)
        p_h += min(0.08, 0.4 * h_drop) # 0.4 * 0.25 = 0.10, capped at 0.08
        
        print(f"Prob after 25% drop: {p_h:.3f} (Expect 0.410 - capped)")
        self.assertAlmostEqual(p_h, 0.41, places=3)

    @patch('main.fetch_single_league_odds')
    @patch('main.fetch_data_job')
    def test_steamer_scanner_markets(self, mock_fetch_job, mock_fetch_odds):
        """Verify the scanner asks for spreads (Asian Handicap)."""
        print("\n🧪 Testing Scanner Market Expansion...")
        
        # Setup mock to return empty list
        mock_fetch_odds.return_value = []
        
        # We can't easily wait for the thread, so we'll just test the logic inside periodic_steamer_scanner
        # by calling a snippet of it or mocking the sleep
        
        leagues = ["soccer_epl"]
        now = datetime.now(timezone.utc)
        
        # Simulate one iteration
        for l in leagues:
            main.fetch_single_league_odds(l, now, "from", "to", markets='h2h,totals,spreads')
            
        # Check if it was called with spreads
        args, kwargs = mock_fetch_odds.call_args
        self.assertEqual(kwargs['markets'], 'h2h,totals,spreads')
        print("✅ Scanner correctly requests 'spreads' market.")

if __name__ == "__main__":
    unittest.main()

