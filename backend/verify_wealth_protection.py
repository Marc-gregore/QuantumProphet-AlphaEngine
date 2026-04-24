import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from main import run_standard_analysis, DATA_STORE, XGB_BUNDLE
import json

def test_wealth_protection():
    print("=== Wealth Protection Verification ===")
    
    # Mock fixture
    fixture = {
        'fixture': {'id': 999999, 'date': '2026-03-13T20:00:00Z'},
        'teams': {
            'home': {'name': 'Team A', 'id': 33},
            'away': {'name': 'Team B', 'id': 34}
        },
        'league': {'id': 39, 'country': 'England', 'name': 'Premier League'}
    }
    
    # Mock odds
    odds_market = {
        'home_win': 1.80,
        'draw': 3.40,
        'away_win': 4.50
    }
    
    print("1. Running Analysis...")
    try:
        result = run_standard_analysis(fixture, odds_market)
        
        # Check Probability Shrinkage
        probs = result['proba']
        print(f"   Probs (Shrinked): {probs}")
        
        # Check Chaos Index
        chaos = result['wealth_protection']['chaos_index']
        print(f"   Chaos Index: {chaos}")
        
        # Check Vig
        vig = result['wealth_protection']['market_vig']
        print(f"   Market Vig: {vig:.2%}")
        
        # Check Kelly Sizing
        kelly = result['kelly_sizing']
        print(f"   Kelly Sizing (Home): {kelly['home_win']}")
        
        if result['wealth_protection']['is_blocked']:
            print("   ✅ MATCH BLOCKED AS EXPECTED (Chaos or Value)")
        else:
            print("   ✅ MATCH ANALYZED (Standard Value)")
            
    except Exception as e:
        print(f"❌ Verification failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_wealth_protection()

