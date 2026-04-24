"""
XGBoost Model Trainer — Phase 5
================================
Trains on the enriched ml_dataset.csv with real rolling features:
  - home_form, away_form (real rolling win rate)
  - home_avg_gf/ga, away_avg_gf/ga (real rolling goals)
  - h2h_edge (head-to-head advantage)
  - rest_days_home, rest_days_away (fatigue proxy)
  - home_xg, away_xg (from Understat — 99.4% real)
  - elo_diff (ELO strength difference)

Saves model to xgboost_model.pkl
"""

import pandas as pd
import numpy as np
import xgboost as xgb
import pickle
import os
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(BASE_DIR, "ml_dataset.csv")
MODEL_PATH = os.path.join(BASE_DIR, "xgboost_model.pkl")


def train():
    print("📊 Loading enriched dataset...")
    df = pd.read_csv(DATASET_PATH)
    print(f"📁 {len(df)} rows.")

    # Ensure required columns exist with fallbacks
    for col, default in [
        ("drop_home", 0.0), ("drop_away", 0.0),
        ("h2h_edge", 0.0), ("rest_days_home", 7.0), ("rest_days_away", 7.0)
    ]:
        if col not in df.columns:
            df[col] = default

    if "xg_diff" not in df.columns:
        df["xg_diff"] = df["home_xg"] - df["away_xg"]

    def determine_target(row):
        if row["home_goals"] > row["away_goals"]: return 2
        if row["home_goals"] < row["away_goals"]: return 0
        return 1

    df["target"] = df.apply(determine_target, axis=1)

    # Enhanced feature set (Phase 5)
    features = [
        "home_form", "away_form",
        "home_avg_gf", "away_avg_gf",
        "home_avg_ga", "away_avg_ga",
        "home_xg", "away_xg", "xg_diff",
        "home_shots_target", "away_shots_target",
        "elo_diff",
        "drop_home", "drop_away",
        "h2h_edge",
        "rest_days_home", "rest_days_away",
    ]

    X = df[features]
    y = df["target"]

    # Chronological split (never random — would leak future data)
    split_idx = int(len(df) * 0.8)
    X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
    y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]

    print(f"🏋️ Training on {len(X_train)} matches, testing on {len(X_test)}...")

    model = xgb.XGBClassifier(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.03,
        subsample=0.85,
        colsample_bytree=0.85,
        objective="multi:softprob",
        num_class=3,
        random_state=42,
        eval_metric="mlogloss",
        early_stopping_rounds=20,
    )

    model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        verbose=False
    )

    y_pred = model.predict(X_test)
    acc = accuracy_score(y_test, y_pred)

    print(f"\n📈 Test Accuracy: {acc*100:.2f}%")
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred, target_names=["Away", "Draw", "Home"]))

    # Save model with metadata
    model_bundle = {
        "model": model,
        "features": features,
        "accuracy": acc,
    }
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(model_bundle, f)

    print(f"\n✅ Model saved to {MODEL_PATH}")
    print(f"   Features used: {len(features)}")
    print(f"   Best iteration: {model.best_iteration}")


if __name__ == "__main__":
    train()

