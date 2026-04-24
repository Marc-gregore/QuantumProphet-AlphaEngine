
import sys
import os
import numpy as np

# Mocking the engine logic for a quick demonstration
def simulate_match_gsi(home_team, away_team, drop_over, drop_under, h_trans, a_trans, h_tiki, a_tiki):
    gsi_score = 65.0
    
    # 1. Market Goals Support
    if drop_over > 0.08 or drop_under > 0.08:
        gsi_score += 20.0
    elif drop_over < -0.05 or drop_under < -0.05:
        gsi_score -= 15.0
            
    # 2. Tactical DNA Matchup
    if (h_trans > 0.12 and a_trans > 0.12):
        gsi_score += 10.0 # High transition synergy
    elif (h_tiki > 0.12 and a_tiki > 0.12):
        gsi_score += 5.0 # Tactical lock synergy for Under
        
    gsi_score = np.clip(gsi_score, 0, 100)
    return int(gsi_score)

matches_to_test = [
    ("Barcelona", "Sevilla", 0.10, 0.0, 0.15, 0.12), # Market likes Over, High Transition -> Likely high scoring
    ("Hellas Verona", "Genoa", 0.0, 0.12, 0.05, 0.08), # Market likes Under, Low Transition -> Likely low scoring
    ("Le Havre", "Lyon", 0.0, 0.05, 0.08, 0.10), # Neutral
]

print("📊 SIMULATION SNIPER GOALS V2 (GSI) 📊")
print("======================================")
for h, a, d_o, d_u, h_t, a_t in matches_to_test:
    # Adding some dummy tiki factors
    gsi = simulate_match_gsi(h, a, d_o, d_u, h_t, a_t, 0.05, 0.05)
    rec = "UNDER" if d_u > d_o else ("OVER" if d_o > d_u else "NEUTRAL")
    status = "🔥 SYNERGIE FORTE" if gsi > 85 else "⚠️ RISQUE ÉLEVÉ"
    print(f"⚽ {h} vs {a} | GSI: {gsi}/100 | Rec: {rec} | Statut: {status}")

