import pandas as pd
import numpy as np
import xgboost as xgb
import pickle
import os
import json
from datetime import datetime

# Path Configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(BASE_DIR, "ml_dataset.csv")
STEAMERS_PATH = os.path.join(BASE_DIR, "steamers_db.json")
MODEL_PATH = os.path.join(BASE_DIR, "xgboost_model.pkl") # We will overwrite the main one if success

def train():
    print("ðŸš€ Starting ML Model Optimization (V2 - Odds Aware)...")
    
    if not os.path.exists(DATASET_PATH):
        print(f"âŒ Dataset not found at {DATASET_PATH}")
        return

    # 1. Load Core Dataset
    df = pd.read_csv(DATASET_PATH)
    print(f"ðŸ“Š Loaded {len(df)} historical matches.")

    # 2. Enrich with Steamers Data (Odds Movements) if available
    # Since we just started tracking, we might not have much.
    # We add default 0.0 for historical records.
    df['drop_home'] = 0.0
    df['drop_away'] = 0.0
    
    if os.path.exists(STEAMERS_PATH):
        try:
            with open(STEAMERS_PATH, "r", encoding="utf-8") as f:
                steamers = json.load(f)
            
            # Map drops to fixture IDs
            for fix_id, data in steamers.items():
                try:
                    fix_id_int = int(fix_id)
                    idx = df[df['fixture_id'] == fix_id_int].index
                except ValueError:
                    # Handle non-numeric IDs (like demo_1)
                    idx = df[df['fixture_id'] == fix_id].index
                
                if not idx.empty:

                    # Calculate drops if they weren't stored (stored in steamers_db.json now)
                    # Legacy check:
                    open_h = data.get("open_home", 0)
                    open_a = data.get("open_away", 0)
                    # We would need current odds here, but steamers_db only stores open.
                    # Currently main.py calculates drops on the fly.
                    # In a real training scenario, we'd need a full snapshots DB.
                    pass 
        except Exception as e:
            print(f"âš ï¸ Could not merge steamers data: {e}")

    # 3. Prepare Target (Result)
    # Target: 0 = Away Win, 1 = Draw, 2 = Home Win (XGBoost standard)
    def determine_target(row):
        if row['home_goals'] > row['away_goals']: return 2
        if row['home_goals'] < row['away_goals']: return 0
        return 1

    df['target'] = df.apply(determine_target, axis=1)
    
    # Calculate derived features
    df['xg_diff'] = df['home_xg'] - df['away_xg']

    # 4. Feature Selection
    # Adding 'drop_home' and 'drop_away' to the pipeline
    features = [
        'home_form', 'away_form', 'home_avg_gf', 'away_avg_gf', 
        'home_avg_ga', 'away_avg_ga', 'home_xg', 'away_xg', 
        'xg_diff', 'home_shots_target', 'away_shots_target', 
        'elo_diff', 'drop_home', 'drop_away'
    ]
    
    X = df[features]
    y = df['target']

    # 5. Train Model with GridSearchCV for Hyperparameter Tuning
    from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
    
    # We will overwrite the dataset path to the massive one if it exists
    MASSIVE_DATASET = os.path.join(BASE_DIR, "ml_massive_dataset.csv")
    if os.path.exists(MASSIVE_DATASET):
        print("ðŸ“ Massive Dataset detected! Switching context...")
        df = pd.read_csv(MASSIVE_DATASET)
        df['drop_home'] = 0.0
        df['drop_away'] = 0.0
        df['target'] = df.apply(determine_target, axis=1)
        df['xg_diff'] = df['home_xg'] - df['away_xg']
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values('date').reset_index(drop=True)
        X = df[features]
        y = df['target']
        print(f"ðŸ“  {len(df)} matches loaded for Massive context (Chronological OK).")
    
    print(f"ðŸ§  Initiating GridSearchCV Hyperparameter Tuning on {len(X)} samples...")
    
    param_grid = {
        'n_estimators': [100, 200, 300],
        'max_depth': [3, 5, 7],
        'learning_rate': [0.01, 0.05, 0.1],
        'subsample': [0.8, 1.0]
    }

    base_model = xgb.XGBClassifier(
        objective='multi:softprob',
        num_class=3,
        random_state=42
    )
    
    grid_search = GridSearchCV(
        estimator=base_model,
        param_grid=param_grid,
        scoring='neg_log_loss',
        cv=TimeSeriesSplit(n_splits=3),
        verbose=1,
        n_jobs=-1 # Use all CPU cores
    )

    grid_search.fit(X, y)
    best_model = grid_search.best_estimator_

    print(f"ðŸ† Best Parameters found: {grid_search.best_params_}")

    # 6. Save Model
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(best_model, f)
    
    print(f"âœ… Optimized Model saved to {MODEL_PATH}")
    print(f"ðŸ“ˆ Features used: {features}")

if __name__ == "__main__":
    train()

