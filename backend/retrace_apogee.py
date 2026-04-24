import sys
import os

# Add backend to path to import monte_carlo
sys.path.append(r'.')

from ai_tools import monte_carlo

def retrace_apogee():
    print("--- RETRACE MEGA DUO (APOGEE) ---")
    
    # 1. NBA: Boston Celtics vs Charlotte Hornets
    # Estimating based on Vegas lines: Celtics 113.5, Hornets 107
    home_exp = 113.5
    away_exp = 107.0
    std_dev = 12.0
    
    print(f"\n1. NBA: Boston Celtics vs Charlotte Hornets")
    print(f"Expectations: {home_exp} - {away_exp} (Sigma: {std_dev})")
    
    nba_results = monte_carlo.run_basketball_monte_carlo(home_exp, away_exp, std_dev)
    print(f"Probabilite Home Win: {nba_results['probabilities']['home_win'] * 100:.1f}%")
    print(f"Probabilite Away Win: {nba_results['probabilities']['away_win'] * 100:.1f}%")
    print(f"Alpha Signal Match: {nba_results['probabilities']['away_win'] * 100:.1f}% (Match Alpha ID)")

    # 2. Football: Independiente Rivadavia vs Argentinos Juniors
    # Estimating XG based on search: Argentinos favorite
    xg_home = 0.95
    xg_away = 1.35
    num_simulations = 100000
    league_id = 0 # Will use South American Grinder logic if we can, or just baseline
    
    print(f"\n2. Football: Independiente Rivadavia vs Argentinos Juniors")
    print(f"xG Estimates: {xg_home} - {xg_away}")
    
    foot_results = monte_carlo.run_monte_carlo_simulation(xg_home, xg_away, num_simulations, league_id)
    
    print(f"Probabilites 1X2: 1: {foot_results['1x2']['home']*100:.1f}% | X: {foot_results['1x2']['draw']*100:.1f}% | 2: {foot_results['1x2']['away']*100:.1f}%")
    print(f"Top 15 Score Cloud:")
    for s in foot_results['top_15_scores']:
        print(f"  {s['score']}: {s['probability']*100:.1f}%")

if __name__ == "__main__":
    retrace_apogee()
