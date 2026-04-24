import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
import os
import pickle

CSV_FILENAME = "ml_dataset.csv"
MODEL_FILENAME = "xgboost_model.pkl"

def load_and_prepare_data():
    if not os.path.exists(CSV_FILENAME):
        print(f"❌ Erreur: Aucune donnée trouvée dans {CSV_FILENAME}. Lancez d'abord ml_data_scraper.py.")
        return None, None
        
    print(f"📂 Chargement des données depuis {CSV_FILENAME}...")
    df = pd.read_csv(CSV_FILENAME)
    
    if len(df) < 50:
        print("⚠️ Attention: Pas assez de données pour un entraînement robuste (< 50 matchs). Le modèle risque d'être imprécis.")
        
    # Feature Engineering (Création de nouvelles colonnes intelligentes pour le ML)
    print("⚙️ Préparation des données (Feature Engineering)...")
    
    # xG Delta
    df['xg_diff'] = df['home_xg'] - df['away_xg']
    # Possession Delta
    df['possession_diff'] = df['home_possession'] - df['away_possession']
    # Shots Delta
    df['shots_diff'] = df['home_shots_target'] - df['away_shots_target']
    
    # Define Target (0: Away Win, 1: Draw, 2: Home Win)
    conditions = [
        (df['home_goals'] > df['away_goals']),
        (df['home_goals'] == df['away_goals']),
        (df['home_goals'] < df['away_goals'])
    ]
    choices = [2, 1, 0]
    df['match_result'] = np.select(conditions, choices, default=1)
    
    # Features to train on (Deep Intel Upgrade) - Noise reduction
    # Removed 'possession' as it represents noise (tiki-taka traps)
    features = [
        'home_form', 'away_form',
        'home_avg_gf', 'away_avg_gf',
        'home_avg_ga', 'away_avg_ga',
        'home_xg', 'away_xg', 'xg_diff', 
        'home_shots_target', 'away_shots_target', 'shots_diff',
        'elo_diff'
    ]
    
    X = df[features]
    y = df['match_result']
    
    return X, y

def train_model():
    X, y = load_and_prepare_data()
    if X is None:
        return
        
    print("🧠 Séparation des données (80% Entraînement / 20% Test)...")
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    print("🚀 Début de l'entraînement XGBoost Classifier...")
    # Using XGBoost Classifier
    model = xgb.XGBClassifier(
        objective='multi:softprob', 
        num_class=3, 
        eval_metric='mlogloss',
        max_depth=4,
        learning_rate=0.1,
        n_estimators=100,
        subsample=0.8,
        colsample_bytree=0.8,
        use_label_encoder=False
    )
    
    model.fit(X_train, y_train)
    print("✅ Entraînement terminé !")
    
    # Evaluation
    y_pred = model.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    
    print(f"📊 Précision (Accuracy) sur le jeu de test : {acc * 100:.2f}%")
    print("\n📈 Classification Report :")
    print(classification_report(y_test, y_pred, target_names=["Away Win", "Draw", "Home Win"]))
    
    # Save Model
    with open(MODEL_FILENAME, 'wb') as f:
        pickle.dump(model, f)
    print(f"💾 Modèle sauvegardé sous : {MODEL_FILENAME}. (Prêt à être utilisé par main.py)")

if __name__ == "__main__":
    train_model()

