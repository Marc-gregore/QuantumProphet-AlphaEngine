import pandas as pd
import numpy as np
import xgboost as xgb
import pickle
import os
from sklearn.metrics import accuracy_score, classification_report, log_loss, precision_score
from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import TimeSeriesSplit
from sklearn.preprocessing import LabelEncoder
from scipy.stats import poisson

# Path Configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(BASE_DIR, "ml_clean_dataset.csv")
MODEL_PATH = os.path.join(BASE_DIR, "models", "xgboost_model.pkl")

def get_poisson_probs(lh, la):
    ph, pd_, pa = 0.0, 0.0, 0.0
    for h in range(7):
        for a in range(7):
            p = poisson.pmf(h, lh) * poisson.pmf(a, la)
            if h > a: ph += p
            elif h == a: pd_ += p
            else: pa += p
    tot = ph + pd_ + pa
    if tot == 0: return 0.33, 0.33, 0.34
    return ph/tot, pd_/tot, pa/tot

def train():
    print(f"ðŸš€ Starting Phase 7: Meta-Model Training (Selective Accuracy)...")
    print(f"ðŸ“Š Loading dataset from {DATASET_PATH}...")
    df = pd.read_csv(DATASET_PATH)
    if 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date').reset_index(drop=True)
    print(f"ðŸ“  {len(df)} matches loaded (Chronological Sort OK).")

    # 1. Meta-Feature Engineering (Poisson & Agreement)
    print("ðŸ§  Engineering Poisson Meta-Features...")
    p_probs = []
    for _, row in df.iterrows():
        lh = max(0.1, float(row.get("home_xg", 1.5) or 1.5))
        la = max(0.1, float(row.get("away_xg", 1.1) or 1.1))
        p_probs.append(get_poisson_probs(lh, la))
    
    p_probs = np.array(p_probs)
    df['poisson_h'] = p_probs[:, 0]
    df['poisson_d'] = p_probs[:, 1]
    df['poisson_a'] = p_probs[:, 2]
    
    # Agreement Signal: Does the Poisson favored team match the ELO favored team?
    df['agreement_elo_poisson'] = ((df['home_xg'] > df['away_xg']) & (df['elo_diff'] > 0)).astype(int)
    
    # Outcome Target
    def determine_target(row):
        if row['home_goals'] > row['away_goals']: return 2
        if row['home_goals'] < row['away_goals']: return 0
        return 1
    df['target'] = df.apply(determine_target, axis=1)

    # Label Encode League
    le = LabelEncoder()
    df['league_encoded'] = le.fit_transform(df['league_id'].astype(str))

    features = [
        'home_form', 'away_form', 'home_avg_gf', 'away_avg_gf', 
        'home_avg_ga', 'away_avg_ga', 'home_xg', 'away_xg', 
        'elo_diff', 'league_encoded',
        'poisson_h', 'poisson_d', 'poisson_a', 'agreement_elo_poisson'
    ]

    # Clean optional features
    for opt in ['drop_home', 'drop_away', 'h2h_edge', 'rest_days_home', 'rest_days_away']:
        if opt in df.columns:
            features.append(opt)
            df[opt] = df[opt].fillna(0)

    X = df[features]
    y = df['target']

    # Chronological Split
    split_idx = int(len(df) * 0.8)
    X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
    y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]

    print(f"ðŸ‹ï¸ Training V4 Meta-Model on {len(X_train)} samples...")

    base_model = xgb.XGBClassifier(
        n_estimators=400,
        max_depth=5, # Increased from 4 to 5 for better precision on large dataset
        learning_rate=0.03,
        subsample=0.8,
        colsample_bytree=0.8,
        objective='multi:softprob',
        num_class=3,
        random_state=42,
        eval_metric='mlogloss'
    )

    # Time-aware Calibration (No future leakage)
    tscv = TimeSeriesSplit(n_splits=3)
    calibrated_model = CalibratedClassifierCV(
        estimator=base_model,
        method='isotonic',
        cv=tscv
    )

    calibrated_model.fit(X_train, y_train)

    # 4. Rigorous Evaluation
    probs = calibrated_model.predict_proba(X_test)
    y_pred = np.argmax(probs, axis=1)
    acc = accuracy_score(y_test, y_pred)
    
    # Check Precision for Home Wins (Target 2)
    precision_h = precision_score(y_test, y_pred, labels=[2], average='macro')
    precision_a = precision_score(y_test, y_pred, labels=[0], average='macro')

    print(f"\nðŸ“ˆ V4 Performance:")
    print(f"   Accuracy   : {acc*100:.2f}%")
    print(f"   Precision H: {precision_h*100:.2f}%")
    print(f"   Precision A: {precision_a*100:.2f}%")
    
    # Bucket Analysis for Top 10% high confidence
    confidences = np.max(probs, axis=1)
    top_threshold = np.percentile(confidences, 90)
    mask_top = confidences >= top_threshold
    acc_top = accuracy_score(y_test[mask_top], y_pred[mask_top])
    print(f"   Elite Win-Rate (Top 10% Conf): {acc_top*100:.2f}% at threshold >{top_threshold:.3f}")

    # 5. Save Model Bundle
    model_bundle = {
        "model": calibrated_model,
        "features": features,
        "accuracy": acc,
        "precision_h": precision_h,
        "precision_a": precision_a,
        "label_encoder": le,
        "elite_threshold": top_threshold,
        "timestamp": pd.Timestamp.now().isoformat(),
        "version": "7.0 (Precision Meta-Model)"
    }

    with open(MODEL_PATH, "wb") as f:
        pickle.dump(model_bundle, f)

    print(f"\nâœ… Model Phase 7 saved to {MODEL_PATH}")

if __name__ == "__main__":
    train()

