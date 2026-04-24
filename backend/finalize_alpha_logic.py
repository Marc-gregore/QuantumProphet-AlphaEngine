
import os
import sys

path = './main.py'
with open(path, 'r', encoding='utf-8', errors='ignore') as f:
    lines = f.readlines()

def_line = -1
for i, line in enumerate(lines):
    if 'def generate_alpha_combos' in line:
        def_line = i
        break

if def_line == -1:
    print("Function not found")
    sys.exit(1)

# Find the end of the function (the return statement)
ret_line = -1
for i in range(def_line, len(lines)):
    if 'return tickets' in lines[i]:
        ret_line = i
        break

if ret_line == -1:
    print("Return not found")
    sys.exit(1)

new_func = """
def generate_alpha_combos(matches: list):
    import time
    # On prend TOUT ce qui ressemble à un signal Alpha/Steamer
    alpha_candidates = [m for m in matches if m.get("steamer") or m.get("is_alpha")]
    
    if not alpha_candidates:
        return []

    # Tri par Sigma décroissant pour la qualité
    alpha_candidates.sort(key=lambda x: (x.get("steamer", {}).get("sigma", 0)), reverse=True)

    tickets = []
    
    # 1. ULTIMATE TREBLE (Top 3)
    if len(alpha_candidates) >= 3:
        treble_picks = []
        total_prob = 1.0
        for t in alpha_candidates[:3]:
            treble_picks.append({
                "match": f"{t.get('home_team')} v {t.get('away_team')}",
                "market": t.get("steamer", {}).get("market", "Moneyline"),
                "mega_index": round(t.get("prob", 0.5) * 100, 1),
                "value_edge": {"pct": round(t.get("edge", 0) * 100, 1), "bookmaker": "Pinnacle"}
            })
            total_prob *= t.get("prob", 0.5)
        tickets.append({
            "id": f"treble_{int(time.time())}",
            "type": "ULTIMATE TREBLE",
            "avg_confidence": round(total_prob * 100, 1),
            "picks": treble_picks,
            "agreement_level": "Elite"
        })

    # 2. ALPHA SIGMA 3+ ENSEMBLE (The user's special request)
    # On prend tous les matchs avec Sigma >= 3.0
    sigma_3plus = [m for m in alpha_candidates if m.get("steamer", {}).get("sigma", 0) >= 3.0]
    if sigma_3plus:
        ensemble_picks = []
        for s in sigma_3plus:
            ensemble_picks.append({
                "match": f"{s.get('home_team')} v {s.get('away_team')}",
                "market": s.get("steamer", {}).get("market", "Moneyline"),
                "mega_index": round(s.get("prob", 0.5) * 100, 1),
                "value_edge": {"pct": round(s.get("edge", 0) * 100, 1), "bookmaker": "Pinnacle"}
            })
        
        # Confiance moyenne (conservatrice)
        avg_conf = round(sum(p['mega_index'] for p in ensemble_picks) / len(ensemble_picks), 1)
        
        tickets.append({
            "id": f"ensemble_{int(time.time())}",
            "type": "ALPHA SIGMA 3+ ENSEMBLE",
            "avg_confidence": avg_conf,
            "picks": ensemble_picks,
            "agreement_level": "Sigma Overload"
        })

    return tickets
"""

# Replace the block
final_lines = lines[:def_line] + [new_func] + lines[ret_line+1:]

with open(path, 'w', encoding='utf-8') as f:
    f.writelines(final_lines)

print("Alpha Sigma 3+ Ensemble Finalized and Simplified")
