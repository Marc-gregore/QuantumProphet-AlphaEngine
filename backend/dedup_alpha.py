
import sys
import os

path = './main.py'
if not os.path.exists(path):
    print("File not found")
    sys.exit(1)

with open(path, 'r', encoding='utf-8', errors='ignore') as f:
    lines = f.readlines()

new_lines = []
skip = False
for line in lines:
    if 'def generate_alpha_combos' in line:
        skip = True
    if skip and 'return tickets' in line:
        # We also want to skip the 'return tickets' line itself
        skip = False
        continue # skip the return line
    if not skip:
        new_lines.append(line)

# Now we have a clean main.py without generate_alpha_combos.
# Let's find where to insert it. A good place is before the first endpoint that uses it.
# Or just keep it where it was generally.
insert_idx = -1
for i, line in enumerate(new_lines):
    if '@app.get("/api/alpha/combos")' in line:
        insert_idx = i
        break

if insert_idx == -1:
    insert_idx = len(new_lines)

final_function = """
def generate_alpha_combos(matches: list):
    \"\"\"
    Système Hyper-Sélectif Alpha : Création de tickets convergents.
    Final Version (Deduplicated).
    \"\"\"
    import time
    alpha_candidates = []
    for m in matches:
        if m.get("is_alpha") and m.get("steamer"):
            alpha_candidates.append(m)
    
    if not alpha_candidates:
        return []

    # Sort by Sigma decr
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
            "id": "combo_treble_" + str(int(time.time())),
            "type": "ULTIMATE TREBLE",
            "avg_confidence": round(total_prob * 100, 1),
            "picks": treble_picks,
            "agreement_level": "High Convergence"
        })
        
    # 2. DOUBLE SHARP (Top 2)
    if len(alpha_candidates) >= 2:
        double_picks = []
        total_prob = 1.0
        for d in alpha_candidates[:2]:
            double_picks.append({
                "match": f"{d.get('home_team')} v {d.get('away_team')}",
                "market": d.get("steamer", {}).get("market", "Moneyline"),
                "mega_index": round(d.get("prob", 0.5) * 100, 1),
                "value_edge": {"pct": round(d.get("edge", 0) * 100, 1), "bookmaker": "Pinnacle"}
            })
            total_prob *= d.get("prob", 0.5)
            
        tickets.append({
            "id": "combo_double_" + str(int(time.time())),
            "type": "DOUBLE SHARP",
            "avg_confidence": round(total_prob * 100, 1),
            "picks": double_picks,
            "agreement_level": "Tactical Edge"
        })

    # 3. ALPHA SIGMA 3+ ENSEMBLE (All Matches > 3 Sigma)
    sigma_matches = [m for m in alpha_candidates if m.get("steamer", {}).get("sigma", 0) >= 3.0]
    if len(sigma_matches) > 0:
        ensemble_picks = []
        comb_prob = 1.0
        for sm in sigma_matches:
            ensemble_picks.append({
                "match": f"{sm.get('home_team')} v {sm.get('away_team')}",
                "market": sm.get("steamer", {}).get("market", "Moneyline"),
                "mega_index": round(sm.get("prob", 0.5) * 100, 1),
                "value_edge": {"pct": round(sm.get("edge", 0) * 100, 1), "bookmaker": "Pinnacle"}
            })
            comb_prob *= max(0.4, sm.get("prob", 0.5))
        
        tickets.append({
            "id": "combo_sigma3_" + str(int(time.time())),
            "type": "ALPHA SIGMA 3+ ENSEMBLE",
            "avg_confidence": round(comb_prob * 100, 1),
            "picks": ensemble_picks,
            "agreement_level": "Sigma Overload (Expanded)"
        })

    return tickets

"""

new_lines.insert(insert_idx, final_function)

with open(path, 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print("Deduplication and Alpha Upgrade Successful")
