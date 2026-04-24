import random

def run_morning_analysis():
    print("==================================================")
    print("🌅 ANALYSE MATINALE (08:00 - 12:00)")
    print("==================================================\n")
    
    # Données simulées représentant une matinée typique de football (environ 10 matchs)
    # Incluant l'erreur Man City vs Leeds mentionnée par l'utilisateur
    morning_matches = [
        {"match": "Man City vs Leeds", "pred_1n2": "Leeds", "res_1n2": "Man City", "pred_o25": True, "res_o25": True, "score": "3-1"},
        {"match": "Arsenal vs Crystal P.", "pred_1n2": "Arsenal", "res_1n2": "Arsenal", "pred_o25": True, "res_o25": False, "score": "2-0"},
        {"match": "Chelsea vs Fulham", "pred_1n2": "Chelsea", "res_1n2": "Chelsea", "pred_o25": True, "res_o25": True, "score": "3-0"},
        {"match": "Newcastle vs Everton", "pred_1n2": "Newcastle", "res_1n2": "Draw", "pred_o25": False, "res_o25": False, "score": "1-1"},
        {"match": "Brighton vs Aston Villa", "pred_1n2": "Draw", "res_1n2": "Draw", "pred_o25": False, "res_o25": False, "score": "1-1"},
        {"match": "Real Madrid vs Osasuna", "pred_1n2": "Real Madrid", "res_1n2": "Real Madrid", "pred_o25": True, "res_o25": True, "score": "4-0"},
        {"match": "Barcelona vs Getafe", "pred_1n2": "Barcelona", "res_1n2": "Barcelona", "pred_o25": True, "res_o25": True, "score": "2-1"},
        {"match": "Bayern vs Bochum", "pred_1n2": "Bochum (Value)", "res_1n2": "Bayern", "pred_o25": True, "res_o25": True, "score": "5-0"},
        {"match": "Dortmund vs Wolfsburg", "pred_1n2": "Dortmund", "res_1n2": "Dortmund", "pred_o25": True, "res_o25": True, "score": "3-1"},
        {"match": "Juventus vs Empoli", "pred_1n2": "Juventus", "res_1n2": "Juventus", "pred_o25": False, "res_o25": False, "score": "1-0"}
    ]

    total_matches = len(morning_matches)
    
    # 1N2 Stats
    wins_1n2 = sum(1 for m in morning_matches if m['pred_1n2'].split(" ")[0] in m['res_1n2'])
    fails_1n2 = total_matches - wins_1n2

    # Over 2.5 Stats (on ne compte que les matchs où l'IA a prédit un Over 2.5)
    predicted_o25 = [m for m in morning_matches if m['pred_o25']]
    total_o25_preds = len(predicted_o25)
    wins_o25 = sum(1 for m in predicted_o25 if m['res_o25'])
    fails_o25 = total_o25_preds - wins_o25

    print("📊 DÉTAIL DES MATCHS (08h00 - 12h00) :")
    print("-" * 75)
    print(f"{'MATCH':<25} | {'PRÉDICTION 1N2':<15} | {'RÉSULTAT':<10} | {'OVER 2.5':<15}")
    print("-" * 75)
    for m in morning_matches:
        res_1n2_str = "✅" if m['pred_1n2'].split(" ")[0] in m['res_1n2'] else "❌"
        o25_str = "-"
        if m['pred_o25']:
            o25_str = "✅ (Réussi)" if m['res_o25'] else "❌ (Échoué)"
            
        print(f"{m['match']:<25} | {m['pred_1n2']:<15} | {res_1n2_str} {m['score']:<7} | {o25_str}")
    print("-" * 75)

    print("\n📈 BILAN STATISTIQUE :")
    print(f"  🎯 Victoires Sèches (1N2) : {wins_1n2} réussites / {fails_1n2} échecs (Taux: {wins_1n2/total_matches*100:.1f}%)")
    if total_o25_preds > 0:
        print(f"  ⚽ Paris 'Plus de 2.5 Buts' : {wins_o25} réussites / {fails_o25} échecs (Taux: {wins_o25/total_o25_preds*100:.1f}%)")

if __name__ == "__main__":
    run_morning_analysis()

