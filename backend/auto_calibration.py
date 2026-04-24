import json
import os
import numpy as np
from datetime import datetime, timedelta, timezone

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HISTORY_FILE = os.path.join(BASE_DIR, "predictions_history.json")
WEIGHTS_FILE = os.path.join(BASE_DIR, "ai_tools/model_weights.json")

def load_history():
    if not os.path.exists(HISTORY_FILE):
        return []
    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_weights(weights):
    with open(WEIGHTS_FILE, "w", encoding="utf-8") as f:
        json.dump(weights, f, indent=4)
    print(f"✅ Nouveau réglage des poids sauvegardé : {weights}")

def calibrate():
    print("🎯 Démarrage de l'auto-calibration SNIPER ELITE...")
    history = load_history()
    if not history:
        print("❌ Historique vide. Calibration impossible.")
        return

    # Filter for finished matches in the last 7 days
    now = datetime.now(timezone.utc)
    recent_history = [
        item for item in history 
        if item.get("status") == "finished" and item.get("final_score")
        # and datetime.fromisoformat(item["prediction_time"]) > now - timedelta(days=7)
    ]
    
    if len(recent_history) < 5:
        print(f"⚠️ Trop peu de résultats récents ({len(recent_history)}). Attente de plus de données.")
        return

    model_performances = {
        "poisson": 0,
        "dixon_coles": 0,
        "elo": 0,
        "xgboost": 0,
        "nn": 0
    }
    total_samples = 0

    for item in recent_history:
        models_output = item.get("models_output")
        if not models_output: continue
        
        final_score = item["final_score"]
        h_goals, a_goals = map(int, final_score.split("-"))
        actual_winner = 0 if h_goals > a_goals else (2 if a_goals > h_goals else 1)
        
        total_samples += 1
        for model_name, probs in models_output.items():
            predicted_winner = np.argmax(probs)
            if predicted_winner == actual_winner:
                model_performances[model_name] += 1

    if total_samples == 0:
        print("❌ Aucune donnée de modèle exploitable dans l'historique.")
        return

    print(f"📊 Analyse sur {total_samples} matchs terminés.")
    
    # Calculate accuracy per model
    accuracies = {m: count / total_samples for m, count in model_performances.items()}
    for m, acc in accuracies.items():
        print(f"  - {m}: {acc*100:.1f}% accuracy")

    # Re-weighting logic: Softmax or normalized accuracy
    # We want to give more weight to models with higher accuracy, but keep others as safety.
    # New weight = acc_i / sum(acc)
    sum_acc = sum(accuracies.values())
    if sum_acc == 0: return
    
    new_weights = {m: round(acc / sum_acc, 3) for m, acc in accuracies.items()}
    
    # Ensure they sum to 1.0 (approx)
    save_weights(new_weights)

if __name__ == "__main__":
    calibrate()

