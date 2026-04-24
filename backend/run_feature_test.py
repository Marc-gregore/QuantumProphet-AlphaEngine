
import sys
import os
import json
from datetime import datetime, timedelta, timezone

# Add backend to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import main
import lineups

def run_feature_test_report():
    print("ðŸ† GENERATING DETAILED FEATURE IMPACT REPORT...")
    
    # Mocking some fixtures to test our new logic
    fixtures_to_test = [
        {
            "fixture": {"id": 1, "date": (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat()},
            "league": {"id": 61, "name": "Ligue 1"},
            "teams": {
                "home": {"id": 85, "name": "Paris Saint Germain"},
                "away": {"id": 94, "name": "Lorient"}
            }
        },
        {
            "fixture": {"id": 2, "date": (datetime.now(timezone.utc) + timedelta(minutes=45)).isoformat()},
            "league": {"id": 39, "name": "Premier League"},
            "teams": {
                "home": {"id": 33, "name": "Manchester United"},
                "away": {"id": 34, "name": "Newcastle"}
            }
        },
        {
            "fixture": {
                "id": 3, 
                "date": (datetime.now(timezone.utc) + timedelta(minutes=60)).isoformat(),
                "venue": {"name": "Stade VÃ©lodrome"},
                "referee": "Mateu Lahoz"
            },
            "league": {"id": 61, "name": "Ligue 1"},
            "teams": {
                "home": {"id": 81, "name": "Marseille"},
                "away": {"id": 80, "name": "Lyon"}
            }
        }
    ]
    
    # Injecting Fake Rankings
    main.STANDINGS_CACHE[61] = (datetime.now(), [
        {"team": {"id": 85, "name": "PSG"}, "rank": 1, "points": 80},
        {"team": {"id": 81, "name": "Marseille"}, "rank": 2, "points": 70}
    ])
    
    # Injecting Missing Sniper
    lineups.TOP_SCORER_CACHE["85_61"] = ["K. Mbappe"]
    lineups.INJURY_CACHE["1"] = [{"team": {"id": 85}, "player": {"name": "K. Mbappe"}}]
    
    # Injecting Rotten Luck for Man Utd
    # We'll mock the get_live_stats inside the loop or just rely on the heuristic
    
    report = "# ðŸ“Š Backtest Analysis: New Motivation & Injury Features\n\n"
    
    for f in fixtures_to_test:
        h_name = f['teams']['home']['name']
        a_name = f['teams']['away']['name']
        print(f"Analyzing {h_name} vs {a_name}...")
        
        # We manually call the analysis parts to see the thoughts
        # This simulates the internal logic of analyze_match
        
        # 1. PSG Case: Gap + Missing Sniper
        if f['fixture']['id'] == 1:
            h_stats = {"elo": 1800, "form": 0.8, "possession": 65, "shots_on_target": 6, "luck_factor": 1.0}
            a_stats = {"elo": 1400, "form": 0.4, "possession": 35, "shots_on_target": 2, "luck_factor": 1.0}
        elif f['fixture']['id'] == 2:
            # 2. Man Utd Case: Rotten Luck (Frustration)
            h_stats = {"elo": 1650, "form": 0.5, "possession": 55, "shots_on_target": 7, "luck_factor": 0.6, "goals_scored": 12, "goals_conceded": 10}
            a_stats = {"elo": 1600, "form": 0.6, "possession": 45, "shots_on_target": 4, "luck_factor": 1.0}
        else:
            # 3. Marseille Case: Hostile Stadium + Referee
            h_stats = {"elo": 1620, "form": 0.7, "possession": 50, "shots_on_target": 5, "luck_factor": 1.0}
            a_stats = {"elo": 1580, "form": 0.5, "possession": 50, "shots_on_target": 3, "luck_factor": 1.0}

        # Run Logic
        ai_thoughts = []
        
        # Motivation
        h_mot_mod, h_mot_reason = main.calculate_motivation_modifier(h_stats, h_name, True)
        a_mot_mod, a_mot_reason = main.calculate_motivation_modifier(a_stats, a_name, False)
        if h_mot_reason: ai_thoughts.append(h_mot_reason)
        if a_mot_reason: ai_thoughts.append(a_mot_reason)
        
        # Gap
        standings = main.fetch_league_standings(f['league']['id'])
        h_gap_mod, h_gap_reason, h_low_rel_test = main.calculate_gap_modifier(f['teams']['home']['id'], standings, h_name)
        if h_gap_reason: ai_thoughts.append(h_gap_reason)
        
        # Injury Sniper
        impact_h = lineups.get_lineup_impact(f['fixture']['id'], f['teams']['home']['id'], {}, f['league']['id'])
        if impact_h < 0.9:
            ai_thoughts.append("ðŸŽ¯ SNIPER ABSENT : Le meilleur buteur est Ã  l'infirmerie. (-15% puissance)")

        # Stadium & Referee
        venue = f.get("fixture", {}).get("venue", {}).get("name", "")
        ref = f.get("fixture", {}).get("referee", "")
        stad_mod, stad_reason = main.calculate_stadium_hostility(venue)
        ref_mod, ref_reason = main.calculate_referee_impact(ref)
        if stad_reason: ai_thoughts.append(stad_reason)
        if ref_reason: ai_thoughts.append(ref_reason)

        report += f"## {h_name} vs {a_name}\n"
        report += "### AI Thoughts:\n"
        for thought in ai_thoughts:
            report += f"- {thought}\n"
        report += "\n---\n"

    with open(os.path.join(os.path.dirname(__file__), "feature_impact_report.md"), "w", encoding="utf-8") as rf:
            rf.write(report)
            
    print("âœ… Report generated: feature_impact_report.md")

if __name__ == "__main__":
    run_feature_test_report()

