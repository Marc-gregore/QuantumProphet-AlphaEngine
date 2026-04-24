import requests
import json
import os

API_BASE = "http://localhost:8000/api"
headers = {'X-API-Key': 'ValueBet_Secure_Key_2024'}

def generate():
    print("Récupération de la liste des matchs du jour...")
    try:
        r = requests.get(f"{API_BASE}/matches?date=2026-03-18", headers=headers)
        r.raise_for_status()
        data = r.json()
        matches = data.get("matches", [])
    except Exception as e:
        print(f"Error fetching matches list: {e}")
        return
        
    if not matches:
        print("Aucun match disponible.")
        return
        
    print(f"{len(matches)} matchs trouvés. Analyse des attentes (EV)...")
    
    report = []
    report.append("--- RAPPORTS D'EXPECTATION MATHEMATIQUE ---")
    report.append(f"TOTAL MATCHS : {len(matches)}")
    report.append("=" * 60)
    
    # Analyze the matches
    for m_light in matches:
        match_id = m_light.get("id")
        if not match_id: continue
        
        try:
            r_ai = requests.get(f"{API_BASE}/analyze/{match_id}", headers=headers)
            if r_ai.status_code != 200:
                continue
                
            m = r_ai.json()
            # Handle possible nested structure
            if "match" in m: m = m["match"]
            
            report.append(f"\n⚽ {m.get('home_team')} vs {m.get('away_team')} ({m.get('league')})")
            
            odds = m.get('odds', {})
            ai = m.get('ai_analysis', m)
            mc = ai.get('monte_carlo', m.get('monte_carlo', {}))
            
            if not mc:
                report.append(" [!] Données d'analyse incomplètes.")
                continue
                
            # Bookmaker Odds
            bm_h = odds.get('home_win', 0)
            bm_d = odds.get('draw', 0)
            bm_a = odds.get('away_win', 0)
            bm_o25 = odds.get('over_2_5', 0)
            bm_u25 = odds.get('under_2_5', 0)
            
            report.append(f"💶 BOOKMAKER 1X2 : 1: {bm_h}  |  X: {bm_d}  |  2: {bm_a}")
            
            if '1x2' in mc:
                mc_1x2 = mc['1x2']
                ai_h_prob, ai_d_prob, ai_a_prob = mc_1x2.get('home',0), mc_1x2.get('draw',0), mc_1x2.get('away',0)
                
                ai_h_odd = 1/max(0.001, ai_h_prob)
                ai_d_odd = 1/max(0.001, ai_d_prob)
                ai_a_odd = 1/max(0.001, ai_a_prob)
                report.append(f"🧠 IA THEORIQUE  : 1: {ai_h_odd:.2f} | X: {ai_d_odd:.2f} | 2: {ai_a_odd:.2f}")
                
                ev_h = (bm_h * ai_h_prob) - 1 if bm_h > 0 else 0
                ev_d = (bm_d * ai_d_prob) - 1 if bm_d > 0 else 0
                ev_a = (bm_a * ai_a_prob) - 1 if bm_a > 0 else 0
                
                def format_ev(ev):
                    base = f"{ev*100:+.2f}%"
                    if ev > 0.05: return f"🔥🔥 {base} [MEGA VALUE]"
                    elif ev > 0.02: return f"🔥 {base} [VALUE]"
                    elif ev > 0: return f"✅ {base}"
                    return f"❌ {base}"
                    
                report.append(f"📍 EXPECTATION   : 1: {format_ev(ev_h)} | X: {format_ev(ev_d)} | 2: {format_ev(ev_a)}")
                
                # Goals
                if 'goals' in mc:
                    g = mc['goals']
                    ai_o25_prob = g.get('over_2_5',0)
                    ai_u25_prob = g.get('under_2_5',0)
                    if bm_o25 > 0 and bm_u25 > 0:
                        ai_o25_odd = 1/max(0.001, ai_o25_prob)
                        ai_u25_odd = 1/max(0.001, ai_u25_prob)
                        ev_o25 = (bm_o25 * ai_o25_prob) - 1
                        ev_u25 = (bm_u25 * ai_u25_prob) - 1
                        
                        report.append(f"")
                        report.append(f"💶 BOOKMAKER O/U : O2.5: {bm_o25} | U2.5: {bm_u25}")
                        report.append(f"🧠 IA THEORIQUE  : O2.5: {ai_o25_odd:.2f} | U2.5: {ai_u25_odd:.2f}")
                        report.append(f"📍 EXPECTATION   : O2.5: {format_ev(ev_o25)} | U2.5: {format_ev(ev_u25)}")
                        
                if 'top_exact_scores' in mc:
                     report.append(f"")
                     report.append(f"🔬 MATRICE SCORE : " + " | ".join([f"{s['score']} ({s['probability']*100:.1f}%)" for s in mc['top_exact_scores']]))

            print("\n".join(report[-15:]))
            if len(report) > 300: # Limit length
                 break
        except Exception as e:
            print(f"Erreur d'analyse sur match {match_id}: {e}")

    full_output = "\n".join(report)
    print("\n===============================")
    print("✅ Export Terminé")
    
    with open("expectations_report.txt", "w", encoding="utf-8") as f:
        f.write(full_output)

if __name__ == "__main__":
    generate()

