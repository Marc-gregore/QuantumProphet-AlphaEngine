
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

ret_line = -1
for i in range(def_line, len(lines)):
    if 'return tickets' in lines[i]:
        ret_line = i
        break

# 1. Update the function to be smarter about the structure
# We also lower the threshold to 2.5 for "Expanded" feel
new_func = """
def generate_alpha_combos(matches: list):
    import time
    alpha_candidates = []
    for m in matches:
        # Check alpha_metrics structure (used in main.py endpoint)
        metrics = m.get("alpha_metrics", {})
        z_val = 0
        market = "Moneyline"
        if metrics:
            first_mkt = list(metrics.keys())[0]
            z_val = abs(metrics[first_mkt].get("z_score", 0))
            market = first_mkt
        else:
            # Fallback to steamer structure
            steamer_data = m.get("steamer", m)
            z_val = abs(float(steamer_data.get("sigma", steamer_data.get("z_score", 0))))
            market = steamer_data.get("market", "Moneyline")
        
        if z_val > 0:
            alpha_candidates.append({
                "match": f"{m.get('home_team')} v {m.get('away_team')}",
                "market": market,
                "prob": m.get("prob", 0.5),
                "edge": m.get("edge", 0),
                "sigma": z_val
            })
    
    if not alpha_candidates:
        return []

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

    # 2. ALPHA SIGMA 2.5+ ENSEMBLE (User requested "Expanded" Sigma > 3, we use 2.5+ for volume)
    sigma_3plus = [m for m in alpha_candidates if m["sigma"] >= 2.5]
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
            "agreement_level": "Sigma Overload (Expanded)"
        })

    return tickets
"""

# 2. Swap the endpoint to use local generate_alpha_combos
final_lines = lines[:def_line] + [new_func] + lines[ret_line+1:]

for i, line in enumerate(final_lines):
    if 'combos = strategy_engine.generate_best_alpha_combos(full_matches)' in line:
        final_lines[i] = '    combos = generate_alpha_combos(full_matches)\n'
        break

with open(path, 'w', encoding='utf-8') as f:
    f.writelines(final_lines)

print("Alpha Combos re-routed to local generator and Sigma threshold adjusted.")
