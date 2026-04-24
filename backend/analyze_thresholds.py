import pickle
import numpy as np
import pandas as pd
import os
from sklearn.metrics import accuracy_score

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "xgboost_model.pkl")
DATASET_PATH = os.path.join(BASE_DIR, "ml_massive_dataset.csv") if os.path.exists(os.path.join(BASE_DIR, "ml_massive_dataset.csv")) else os.path.join(BASE_DIR, "ml_dataset.csv")

def analyze():
    if not os.path.exists(MODEL_PATH):
        print("Model not found.")
        return

    with open(MODEL_PATH, "rb") as f:
        bundle = pickle.load(f)
    
    model = bundle.get('model')
    features = bundle.get('features')
    
    df = pd.read_csv(DATASET_PATH)
    
    # Pre-process targets
    def determine_target(row):
        if row['home_goals'] > row['away_goals']: return 2
        if row['home_goals'] < row['away_goals']: return 0
        return 1
    df['target'] = df.apply(determine_target, axis=1)
    
    # Alignment (same logic as trainer v3)
    if 'league_id' in df.columns and bundle.get('label_encoder'):
        le = bundle.get('label_encoder')
        df['league_encoded'] = le.transform(df['league_id'].astype(str))
    else:
        df['league_encoded'] = 0
        
    df['xg_diff'] = df['home_xg'] - df['away_xg']
    for opt in ['drop_home', 'drop_away', 'h2h_edge', 'rest_days_home', 'rest_days_away']:
        if opt not in df.columns: df[opt] = 0.0
        df[opt] = df[opt].fillna(0)

    X = df[features]
    y = df['target']
    
    # Chronological test set (last 20%)
    split_idx = int(len(df) * 0.8)
    X_test = X.iloc[split_idx:]
    y_test = y.iloc[split_idx:]
    
    probs = model.predict_proba(X_test)
    y_pred = np.argmax(probs, axis=1)
    
    confidences = np.max(probs, axis=1)
    
    print("🎯 Confidence Bucket Analysis:")
    buckets = [0.5, 0.6, 0.7, 0.8, 0.9]
    for b in buckets:
        mask = confidences >= b
        if np.any(mask):
            acc = accuracy_score(y_test[mask], y_pred[mask])
            print(f"   Confidence >= {b*100:.0f}%: Win-Rate = {acc*100:.2f}% ({np.sum(mask)} matches)")
        else:
            print(f"   Confidence >= {b*100:.0f}%: No matches")

if __name__ == "__main__":
    analyze()

