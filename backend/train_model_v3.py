import pandas as pd
import numpy as np
import xgboost as xgb
import pickle
import os
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report, log_loss
from sklearn.calibration import CalibratedClassifierCV
from sklearn.preprocessing import LabelEncoder

# Path Configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(BASE_DIR, "ml_dataset.csv")
MASSIVE_DATASET = os.path.join(BASE_DIR, "ml_massive_dataset.csv")
MODEL_PATH = os.path.join(BASE_DIR, "xgboost_model.pkl")

def train():
    print("🚀 Starting Elite Model Calibration (V3)...")
    
    # Load best available dataset
    path = MASSIVE_DATASET if os.path.exists(MASSIVE_DATASET) else DATASET_PATH
    print(f"📊 Loading dataset from {path}...")
    df = pd.read_csv(path)
    print(f"📁 {len(df)} matches loaded.")

    # 1. Feature Engineering
    # Target: 0 = Away, 1 = Draw, 2 = Home
    def determine_target(row):
        if row['home_goals'] > row['away_goals']: return 2
        if row['home_goals'] < row['away_goals']: return 0
        return 1
    
    df['target'] = df.apply(determine_target, axis=1)
    df['xg_diff'] = df['home_xg'] - df['away_xg']
    
    # Optional: Match Importance proxy (Hypothetic based on date)
    # We'll stick to core signals first for stability.

    # 2. League Encoding
    # The model can learn that some leagues have more draws or more home bias.
    le = LabelEncoder()
    if 'league_id' in df.columns:
        df['league_encoded'] = le.fit_transform(df['league_id'].astype(str))
    else:
        df['league_encoded'] = 0

    features = [
        'home_form', 'away_form', 'home_avg_gf', 'away_avg_gf', 
        'home_avg_ga', 'away_avg_ga', 'home_xg', 'away_xg', 
        'xg_diff', 'home_shots_target', 'away_shots_target', 
        'elo_diff', 'league_encoded'
    ]
    
    # Add optional features if they exist
    for opt in ['drop_home', 'drop_away', 'h2h_edge', 'rest_days_home', 'rest_days_away']:
        if opt in df.columns:
            features.append(opt)
            df[opt] = df[opt].fillna(0)

    X = df[features]
    y = df['target']

    # 3. Chronological Split (80/20)
    split_idx = int(len(df) * 0.8)
    X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
    y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]

    print(f"🏋️ Training on {len(X_train)} matches, calibrating/testing on {len(X_test)}...")

    # 4. Base XGBoost with optimized params from V2
    base_model = xgb.XGBClassifier(
        n_estimators=300,
        max_depth=5,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        objective='multi:softprob',
        num_class=3,
        random_state=42,
        eval_metric='mlogloss'
    )

    # 5. Isotonic Calibration
    # 'isotonic' is better than 'sigmoid' when we have enough data (which we do)
    calibrated_model = CalibratedClassifierCV(
        estimator=base_model,
        method='isotonic',
        cv=3 # Use 3-fold cross-validation for calibration
    )

    print("🧠 Fitting Calibrated Model... (This may take a minute)")
    calibrated_model.fit(X_train, y_train)

    # 6. Evaluation
    probs = calibrated_model.predict_proba(X_test)
    y_pred = np.argmax(probs, axis=1)
    acc = accuracy_score(y_test, y_pred)
    loss = log_loss(y_test, probs)

    print(f"\n📈 Test Accuracy: {acc*100:.2f}%")
    print(f"📉 Log Loss: {loss:.4f}")
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred, target_names=["Away", "Draw", "Home"]))

    # 7. Save Model Bundle
    model_bundle = {
        "model": calibrated_model,
        "features": features,
        "accuracy": acc,
        "label_encoder": le if 'league_id' in df.columns else None,
        "timestamp": pd.Timestamp.now().isoformat()
    }

    with open(MODEL_PATH, "wb") as f:
        pickle.dump(model_bundle, f)

    print(f"\n✅ Elite Model saved to {MODEL_PATH}")
    print(f"   Probability Calibration: ISOTONIC")

if __name__ == "__main__":
    train()

