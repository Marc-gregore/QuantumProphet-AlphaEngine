import os
import json
import sqlite3
import hashlib
from datetime import datetime

# Try to import fuzzy matching, fallback to simple string match
try:
    from thefuzz import fuzz
    HAS_FUZZ = True
except ImportError:
    HAS_FUZZ = False

# Configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "valuebet_cache.db")
STEAMERS_PATH = os.path.join(BASE_DIR, "steamers_db.json")
MAPPING_PATH = os.path.join(BASE_DIR, "steamer_mapping.json")
REPORT_PATH = os.path.join(BASE_DIR, "steamer_backtest_report.md")
MIN_DROP = 0.10  # 10% drop to trigger a signal
STAKE = 100.0

def name_match(n1, n2):
    if not n1 or not n2: return False
    if HAS_FUZZ:
        return fuzz.token_sort_ratio(n1.lower(), n2.lower()) > 80
    return n1.lower() == n2.lower()

def run_steamer_backtest():
    print("STEAMER BACKTEST V1: Professional Market Movement Analysis (Enhanced Mapping)")
    
    if not all(os.path.exists(p) for p in [DB_PATH, STEAMERS_PATH, MAPPING_PATH]):
        print("Error: Missing required data files.")
        return

    # 1. Load Data
    with open(STEAMERS_PATH, "r", encoding="utf-8") as f:
        steamers = json.load(f)
    print(f"Loaded {len(steamers):,} odds movement records.")

    with open(MAPPING_PATH, "r", encoding="utf-8") as f:
        mapping = json.load(f)
    print(f"Loaded {len(mapping):,} hash mappings.")

    # 2. Results from DB
    print("Loading Results from DB...")
    results = []
    id_to_name = {}
    
    # Load name mapping from ml_dataset.csv first
    DATASET_PATH = os.path.join(BASE_DIR, "ml_dataset.csv")
    if os.path.exists(DATASET_PATH):
        try:
            import pandas as pd
            df = pd.read_csv(DATASET_PATH)
            df.columns = [c.strip() for c in df.columns]
            for idx, row in df.iterrows():
                h_id = row.get('home_team_id')
                a_id = row.get('away_team_id')
                h_name = row.get('home_team')
                a_name = row.get('away_team')
                if h_id is not None and not pd.isna(h_id):
                    id_to_name[int(h_id)] = h_name
                if a_id is not None and not pd.isna(a_id):
                    id_to_name[int(a_id)] = a_name
            print(f"Loaded {len(id_to_name)} team names from dataset.")
        except Exception as e:
            print(f"Error loading ml_dataset: {e}")

    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        # Load any additional team names from team_stats (structure check)
        c.execute("SELECT team_id, stats_json FROM team_stats")
        for tid, s_json in c.fetchall():
            if tid in id_to_name: continue
            try:
                data = json.loads(s_json)
                # If name was found in nested structure before, keep it
                name = data.get("team", {}).get("name")
                if name: id_to_name[tid] = name
            except: continue
            
        c.execute("SELECT * FROM fixtures_results")
        results = [dict(row) for row in c.fetchall()]
        conn.close()
        print(f"Loaded {len(results)} results from cache.")
    except Exception as e:
        print(f"Error loading DB: {e}")
        return

    history = []
    total_profit = 0
    bets_count = 0
    wins_count = 0
    mapped_count = 0

    # 3. Process matches
    # Optimize by grouping results by date
    results_by_date = {}
    for res in results:
        d = res['match_date'][:10]
        if d not in results_by_date: results_by_date[d] = []
        results_by_date[d].append(res)

    MIN_DROP = 0.05  # 5% drop to trigger a signal
    
    debug_limit = 10
    debug_count = 0

    for f_hash, s_info in steamers.items():
        if f_hash == "demo_5": continue
        
        m_info = mapping.get(f_hash)
        if not m_info: continue
        
        mapped_count += 1
        h_name = m_info["h"]
        a_name = m_info["a"]
        m_date = m_info["date"]
        
        if not m_date or m_date not in results_by_date:
            continue
            
        # Find matching result
        found_res = None
        for res in results_by_date[m_date]:
            res_h = id_to_name.get(res['home_id'])
            res_a = id_to_name.get(res['away_id'])
            
            is_match = name_match(h_name, res_h) and name_match(a_name, res_a)
            
            if is_match:
                found_res = res
                if debug_count < 50:
                    print(f"DEBUG Found Match: {h_name} vs {a_name}")
                    debug_count += 1
                break
        
        if not found_res: continue
        
        # Analyze movements
        opening = {
            "h": s_info.get("open_home"),
            "d": s_info.get("open_draw"),
            "a": s_info.get("open_away")
        }
        
        odds_history = s_info.get("history", [])
        if not odds_history:
            if debug_count < 20: print(f"DEBUG {h_name}: No history")
            continue
            
        current_obj = odds_history[-1].get("odds", {})
        if not current_obj:
            if debug_count < 20: print(f"DEBUG {h_name}: No current odds")
            continue
        
        signals = []
        for side, key in [("Home", "h"), ("Away", "a"), ("Draw", "d")]:
            op = opening.get(key)
            cu = current_obj.get(key)
            if op is not None and cu is not None:
                drop = (float(op) / float(cu)) - 1
                if debug_count < 20:
                    print(f"DEBUG {h_name} {side}: Drop {drop:.1%}")
                if drop >= MIN_DROP:
                    signals.append({"side": side, "odd": float(cu), "drop": drop, "open": float(op)})

        if not signals:
            continue
            
        best_signal = max(signals, key=lambda x: x['drop'])
        bets_count += 1
        
        # Result detection
        h_g = found_res.get('home_goals')
        a_g = found_res.get('away_goals')
        
        if h_g is None or a_g is None:
            if debug_count < 20: print(f"DEBUG {h_name}: Missing result goals")
            continue
            
        actual = "Home" if h_g > a_g else ("Away" if a_g > h_g else "Draw")
        
        win = (best_signal["side"] == actual)
        profit = STAKE * (best_signal["odd"] - 1) if win else -STAKE
        total_profit += profit
        if win: wins_count += 1
        
        if debug_count < 20:
            print(f"DEBUG BET PLACED: {h_name} {best_signal['side']} {best_signal['current'] if 'current' in best_signal else best_signal['odd']} | Profit: {profit}")
            debug_count += 1

        history.append({
            "date": m_date,
            "match": f"{h_name} vs {a_name}",
            "side": best_signal["side"],
            "opening": best_signal["open"],
            "current": best_signal["odd"],
            "drop": f"{best_signal['drop']*100:.1f}%",
            "result": "âœ…" if win else "ðŸ”´",
            "profit": profit
        })

    # Report
    roi = (total_profit / (bets_count * STAKE) * 100) if bets_count > 0 else 0
    win_rate = (wins_count / bets_count * 100) if bets_count > 0 else 0

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write("# Rapport Backtest: StratÃ©gie STEAMERS (Argent Intelligent)\n\n")
        f.write(f"- **PÃ©riode AnalysÃ©e** : DonnÃ©es 2026 (Cache)\n")
        f.write(f"- **Seuil de DÃ©tection** : > {MIN_DROP*100:.0f}% de baisse de cote\n")
        f.write(f"- **Paris IdentifiÃ©s** : {bets_count}\n")
        f.write(f"- **Taux de RÃ©ussite** : {win_rate:.1f}%\n")
        f.write(f"- **ROI Global** : **{roi:+.2f}%**\n")
        f.write(f"- **Profit Net (100â‚¬ fixe)** : {total_profit:+.2f}â‚¬\n\n")
        
        f.write("## ðŸ” Historique des Alertes (Top 50)\n\n")
        f.write("| Date | Match | CÃ´tÃ© | Ouverture | ClÃ´ture | Chute | RÃ©sultat | Profit |\n")
        f.write("|---|---|---|---|---|---|---|---|\n")
        for h in sorted(history, key=lambda x: x['date'], reverse=True)[:50]:
            f.write(f"| {h['date']} | {h['match']} | {h['side']} | {h['opening']:.2f} | {h['current']:.2f} | {h['drop']} | {h['result']} | {h['profit']:+.1f}â‚¬ |\n")

    print(f"Backtest complete. ROI: {roi:.2f}% | Bets: {bets_count}")
    print(f"Report saved to: {REPORT_PATH}")

if __name__ == "__main__":
    run_steamer_backtest()

