import pickle
import numpy as np
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "xgboost_model.pkl")

def verify():
    if not os.path.exists(MODEL_PATH):
        print("❌ Model not found.")
        return

    with open(MODEL_PATH, "rb") as f:
        bundle = pickle.load(f)
    
    print("📊 Model Bundle Verification:")
    print(f"   Accuracy: {bundle.get('accuracy', 'N/A')}")
    print(f"   Timestamp: {bundle.get('timestamp', 'N/A')}")
    print(f"   Features: {bundle.get('features')}")
    
    model = bundle.get('model')
    print(f"   Model Type: {type(model)}")
    
    # Test dummy inference
    # features: [form_h, form_a, gf_h, gf_a, ga_h, ga_a, xg_h, xg_a, xg_diff, shots_h, shots_a, elo_diff, league_enc]
    dummy_features = np.array([[0.6, 0.4, 1.5, 1.2, 1.0, 1.4, 1.8, 1.2, 0.6, 5.0, 3.0, 150, 0]])
    
    # Add optional features if the bundle expects them
    feat_names = bundle.get('features', [])
    for opt in ['drop_home', 'drop_away', 'h2h_edge', 'rest_days_home', 'rest_days_away']:
        if opt in feat_names:
            dummy_features = np.append(dummy_features, [[0.0]], axis=1)

    try:
        if dummy_features.shape[1] != len(feat_names):
             # Adjust shape if mismatch
             dummy_features = np.zeros((1, len(feat_names)))
             
        probs = model.predict_proba(dummy_features)[0]
        print(f"   Sample Prediction Probs (Away/Draw/Home): {probs}")
        print("✅ Inference logic verified.")
    except Exception as e:
        print(f"❌ Inference test failed: {e}")

if __name__ == "__main__":
    verify()

