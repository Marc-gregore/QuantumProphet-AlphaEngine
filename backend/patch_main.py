
import sys

path = './main.py'
with open(path, 'r', encoding='utf-8', errors='ignore') as f:
    lines = f.readlines()

start_idx = -1
for i, line in enumerate(lines):
    if 'def generate_alpha_combos' in line:
        start_idx = i
        break

if start_idx == -1:
    print("Could not find generate_alpha_combos")
    sys.exit(1)

# Find return tickets
end_idx = -1
for i in range(start_idx, len(lines)):
    if 'return tickets' in lines[i]:
        end_idx = i
        break

if end_idx == -1:
    print("Could not find return tickets")
    sys.exit(1)

new_body = [
    '    """\n',
    '    Système Hyper-Sélectif Alpha : Création de tickets convergents.\n',
    '    """\n',
    '    alpha_candidates = []\n',
    '    for m in matches:\n',
    '        if m.get("is_alpha") and m.get("steamer"):\n',
    '            alpha_candidates.append(m)\n',
    '    \n',
    '    if not alpha_candidates:\n',
    '        return []\n',
    '\n',
    '    # TRI PAR SIGMA (Décroissant)\n',
    '    alpha_candidates.sort(key=lambda x: (x.get("steamer", {}).get("sigma", 0)), reverse=True)\n',
    '\n',
    '    tickets = []\n',
    '    \n',
    '    # 1. ULTIMATE TREBLE (Top 3 Confidence)\n',
    '    if len(alpha_candidates) >= 3:\n',
    '        treble_picks = []\n',
    '        total_prob = 1.0\n',
    '        for t in alpha_candidates[:3]:\n',
    '            treble_picks.append({\n',
    '                "match": f"{t.get(\'home_team\')} v {t.get(\'away_team\')}",\n',
    '                "market": t.get("steamer", {}).get("market", "Moneyline"),\n',
    '                "mega_index": round(t.get("prob", 0.5) * 100, 1),\n',
    '                "value_edge": {"pct": round(t.get("edge", 0) * 100, 1), "bookmaker": "Pinnacle"}\n',
    '            })\n',
    '            total_prob *= t.get("prob", 0.5)\n',
    '            \n',
    '        tickets.append({\n',
    '            "id": "combo_treble_" + str(int(time.time())),\n',
    '            "type": "ULTIMATE TREBLE",\n',
    '            "avg_confidence": round(total_prob * 100, 1),\n',
    '            "picks": treble_picks,\n',
    '            "agreement_level": "High Convergence"\n',
    '        })\n',
    '        \n',
    '    # 2. DOUBLE SHARP (Top 2)\n',
    '    if len(alpha_candidates) >= 2:\n',
    '        double_picks = []\n',
    '        total_prob = 1.0\n',
    '        for d in alpha_candidates[:2]:\n',
    '            double_picks.append({\n',
    '                "match": f"{d.get(\'home_team\')} v {d.get(\'away_team\')}",\n',
    '                "market": d.get("steamer", {}).get("market", "Moneyline"),\n',
    '                "mega_index": round(d.get("prob", 0.5) * 100, 1),\n',
    '                "value_edge": {"pct": round(d.get("edge", 0) * 100, 1), "bookmaker": "Pinnacle"}\n',
    '            })\n',
    '            total_prob *= d.get("prob", 0.5)\n',
    '            \n',
    '        tickets.append({\n',
    '            "id": "combo_double_" + str(int(time.time())),\n',
    '            "type": "DOUBLE SHARP",\n',
    '            "avg_confidence": round(total_prob * 100, 1),\n',
    '            "picks": double_picks,\n',
    '            "agreement_level": "Tactical Edge"\n',
    '        })\n',
    '\n',
    '    # 3. ALPHA SIGMA 3+ ENSEMBLE (All matches > 3 Sigma)\n',
    '    sigma_matches = [m for m in alpha_candidates if m.get("steamer", {}).get("sigma", 0) >= 3.0]\n',
    '    if len(sigma_matches) > 0:\n',
    '        ensemble_picks = []\n',
    '        comb_prob = 1.0\n',
    '        for sm in sigma_matches:\n',
    '            ensemble_picks.append({\n',
    '                "match": f"{sm.get(\'home_team\')} v {sm.get(\'away_team\')}",\n',
    '                "market": sm.get("steamer", {}).get("market", "Moneyline"),\n',
    '                "mega_index": round(sm.get("prob", 0.5) * 100, 1),\n',
    '                "value_edge": {"pct": round(sm.get("edge", 0) * 100, 1), "bookmaker": "Pinnacle"}\n',
    '            })\n',
    '            comb_prob *= max(0.4, sm.get("prob", 0.5))\n',
    '        \n',
    '        tickets.append({\n',
    '            "id": "combo_sigma3_" + str(int(time.time())),\n',
    '            "type": "ALPHA SIGMA 3+ ENSEMBLE",\n',
    '            "avg_confidence": round(comb_prob * 100, 1),\n',
    '            "picks": ensemble_picks,\n',
    '            "agreement_level": "Sigma Overload (Expanded)"\n',
    '        })\n',
    '\n',
    '    return tickets\n'
]

import time
# Replace lines from start_idx + 1 up to end_idx inclusive
final_lines = lines[:start_idx+1] + new_body + lines[end_idx+1:]

with open(path, 'w', encoding='utf-8') as f:
    f.writelines(final_lines)

print("Patch applied successfully")
