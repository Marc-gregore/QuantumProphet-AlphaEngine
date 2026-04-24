import sys
import os
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from ai_tools.risk_engine import RiskEngine
from ai_tools.monte_carlo import run_monte_carlo_simulation
from ai_tools.portfolio_optimizer import portfolio_optimizer

def verify_risk_logic():
    print("--- RiskEngine Verification ---")
    # Test drawdown scaling
    re = RiskEngine()
    
    # CASE 1: Standard Bankroll
    res1 = re.calculate_kelly_stake(proba=0.55, odds=2.1, bankroll=1000, initial_bankroll=1000)
    print(f"Normal Bankroll (55% on 2.1): Stake % = {res1['stake_percent']}%")
    
    # CASE 2: High Drawdown (Defensive Mode)
    res2 = re.calculate_kelly_stake(proba=0.55, odds=2.1, bankroll=800, initial_bankroll=1000)
    print(f"800/1000 Bankroll (20% DD): Stake % = {res2['stake_percent']}%")
    if "DEFENSIVE" in res2['recommendation']:
        print("✅ Defensive Mode triggered correctly.")
    
    # CASE 3: Marginal Value (Blocked)
    res3 = re.calculate_kelly_stake(proba=0.50, odds=2.0, bankroll=1000, initial_bankroll=1000, min_edge=0.05)
    print(f"Marginal Value (50% on 2.0): Stake % = {res3['stake_percent']}%")
    if res3['stake_percent'] == 0:
        print("✅ Low edge blocked correctly.")

def verify_chaos_logic():
    print("\n--- Monte Carlo Chaos Detection ---")
    # Test High Chaos Scenario
    # Team A and B with high offensive power but high variance
    mc_high = run_monte_carlo_simulation(xg_home=2.5, xg_away=2.3)
    chaos = mc_high['advanced_metrics']['chaos_index']
    print(f"High Goal Match Chaos: {chaos:.4f}")
    
    # Test Low Chaos Scenario
    mc_low = run_monte_carlo_simulation(xg_home=0.5, xg_away=0.3)
    chaos_low = mc_low['advanced_metrics']['chaos_index']
    print(f"Low Goal Match Chaos: {chaos_low:.4f}")
    
    if 'chaos_index' in mc_high['advanced_metrics']:
        print("✅ Chaos Index present in MC results.")

if __name__ == "__main__":
    verify_risk_logic()
    verify_chaos_logic()

