import pandas as pd
import numpy as np
from sklearn.neural_network import MLPClassifier
import pickle
import os

# Path Configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(BASE_DIR, "ml_clean_dataset.csv")
MODEL_PATH = os.path.join(BASE_DIR, "models", "nn_market_model.pkl")

def train():
    print("🧠 Training Neural Network Market Engine...")
    if not os.path.exists(DATASET_PATH):
        print(f"❌ Error: Dataset {DATASET_PATH} missing.")
        return

    df = pd.read_csv(DATASET_PATH)
    
    # Feature Mapping for NN (7 features)
    # [drop_home, drop_draw, drop_away, elo_diff, h_form, a_form, motivation]
    
    # Synthetic columns for missing ones in ml_clean if necessary
    if 'motivation' not in df.columns:
        df['motivation'] = 0.8 # Default
    
    # Ensure drops exist
    for c in ['drop_home', 'drop_draw', 'drop_away']:
        if c not in df.columns:
            df[c] = 0.0

    features = ['drop_home', 'drop_draw', 'drop_away', 'elo_diff', 'home_form', 'away_form', 'motivation']
    
    # Target (Home Win: 2, Draw: 1, Away: 0)
    def determine_target(row):
        if row['home_goals'] > row['away_goals']: return 2
        if row['home_goals'] < row['away_goals']: return 0
        return 1
    
    df['target'] = df.apply(determine_target, axis=1)
    
    X = df[features].fillna(0)
    y = df['target']
    
    print(f"🏋️ Training MLP on {len(X)} samples...")
    nn = MLPClassifier(
        hidden_layer_sizes=(32, 16),
        max_iter=500,
        activation='relu',
        solver='adam',
        random_state=42
    )
    
    nn.fit(X, y)
    
    # Save Model
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(nn, f)
    
    print(f"✅ NN Model saved to {MODEL_PATH}")

if __name__ == "__main__":
    train()

