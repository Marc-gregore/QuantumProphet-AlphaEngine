import sys
import os
import pickle
import numpy as np

# Adjust path to include backend
backend_path = os.path.dirname(os.path.abspath(__file__))
sys.path.append(backend_path)

def verify_models():
    print("ðŸ” Starting Quantum Brain Verification...")
    
    # 1. XGBoost Check
    xgb_path = os.path.join(backend_path, "models", "xgboost_model.pkl")
    if not os.path.exists(xgb_path):
        # Check root if not in models
        xgb_path = os.path.join(backend_path, "xgboost_model.pkl")
        
    print(f"Checking XGBoost at: {xgb_path}")
    if os.path.exists(xgb_path):
        try:
            with open(xgb_path, "rb") as f:
                bundle = pickle.load(f)
            
            if isinstance(bundle, dict):
                model = bundle["model"]
                features = bundle["features"]
            else:
                model = bundle
                features = getattr(model, 'feature_names_in_', [])
            
            print(f"âœ… XGBoost Loaded. Features ({len(features)}): {features}")
            
            # Mock Prediction
            mock_x = np.zeros((1, len(features)))
            probs = model.predict_proba(mock_x)[0]
            print(f"ðŸ“ˆ Mock Prediction: {probs}")
            if np.allclose(probs, [0.33, 0.33, 0.34], atol=0.01):
                print("âš ï¸ Warning: Model is returning balanced probabilities (Fallback behavior?)")
            else:
                print("âœ¨ Model is PROVIDING predictive variance.")
                
        except Exception as e:
            print(f"âŒ XGBoost Error: {e}")
    else:
        print("âŒ XGBoost File Missing.")

    # 2. NN Check
    nn_path = os.path.join(backend_path, "models", "nn_market_model.pkl")
    print(f"\nChecking NN at: {nn_path}")
    if os.path.exists(nn_path):
        try:
            from ai_tools.nn_engine import nn_engine
            # Temporarily override path in engine for test
            import ai_tools.nn_engine as nne
            nne.NN_MODEL_PATH = nn_path
            engine = nne.NNEngine()
            
            mock_features = [0.05, 0.0, 0.0, 50, 0.6, 0.5, 0.8] # 7 features
            conf, action = engine.predict_market_confidence(mock_features)
            print(f"âœ… NN Loaded. Prediction (Conf: {conf:.2f}, Action: {action})")
        except Exception as e:
            print(f"âŒ NN Error: {e}")
    else:
        print("âŒ NN File Missing.")

if __name__ == "__main__":
    verify_models()

