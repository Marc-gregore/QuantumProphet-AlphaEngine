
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
    # Final Fix: Handling flat objects and z_score (real structure)
    alpha_candidates = []
    for m in matches:
        # Match can be nested OR flat
        steamer_data = m.get("steamer", m) 
        sigma = abs(float(steamer_data.get("sigma", steamer_data.get("z_score", 0))))
        
        if sigma > 0:
            alpha_candidates.append({
                "match": f"{m.get('home_team')} v {m.get('away_team')}",
                "market": steamer_data.get("market", "Moneyline"),
                "prob": m.get("prob", 0.5),
                "edge": m.get("edge", 0),
                "sigma": sigma
            })
    
    if not alpha_candidates:
        return []

    # Sort by Sigma decr
    alpha_candidates.sort(key=lambda x: x["sigma"], reverse=True)

    tickets = []
    
    # 1. ULTIMATE TREBLE (Top 3)
    if len(alpha_candidates) >= 3:
        treble_picks = []
        total_prob = 1.0
        for t in alpha_candidates[:3]:
            treble_picks.append({
                "match": t["match"],
                "market": t["market"],
                "mega_index": round(t["prob"] * 100, 1),
                "value_edge": {"pct": round(t["edge"] * 100, 1), "bookmaker": "Pinnacle"}
            })
            total_prob *= t["prob"]
        tickets.append({
            "id": f"treble_{int(time.time())}",
            "type": "ULTIMATE TREBLE",
            "avg_confidence": round(total_prob * 100, 1),
            "picks": treble_picks,
            "agreement_level": "Elite"
        })

    # 2. ALPHA SIGMA 3+ ENSEMBLE
    sigma_3plus = [m for m in alpha_candidates if m["sigma"] >= 3.0]
    if sigma_3plus:
        ensemble_picks = []
        for s in sigma_3plus:
            ensemble_picks.append({
                "match": s["match"],
                "market": s["market"],
                "mega_index": round(s["prob"] * 100, 1),
                "value_edge": {"pct": round(s["edge"] * 100, 1), "bookmaker": "Pinnacle"}
            })
        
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

final_lines = lines[:def_line] + [new_func] + lines[ret_line+1:]

with open(path, 'w', encoding='utf-8') as f:
    f.writelines(final_lines)

print("Alpha Combos structure FIXED (z_score vs sigma)")
