import numpy as np
from sklearn.neural_network import MLPClassifier
import pickle
import os

# Base directory for models
MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "models")
NN_MODEL_PATH = os.path.join(MODEL_DIR, "nn_market_model.pkl")

class NNEngine:
    def __init__(self):
        self.model = self._load_model()
        
    def _load_model(self):
        if os.path.exists(NN_MODEL_PATH):
            try:
                with open(NN_MODEL_PATH, "rb") as f:
                    return pickle.load(f)
            except Exception as e:
                print(f"⚠️ NN Engine: Error loading model: {e}")
        return self._initialize_fallback_model()

    def _initialize_fallback_model(self):
        # A simple MLP for market movement analysis
        # Features: [drop_home, drop_draw, drop_away, h_elo_diff, h_form, a_form, motivation]
        mlp = MLPClassifier(hidden_layer_sizes=(16, 8), activation='relu', max_iter=1, warm_start=True)
        # Mock fit to initialize
        X_mock = np.zeros((1, 7))
        y_mock = np.array([1]) # 1: Home Win high confidence, 0: Fade, 2: Away Win high confidence
        mlp.fit(X_mock, y_mock)
        return mlp

    def predict_market_confidence(self, features):
        """
        features: [drop_home, drop_draw, drop_away, elo_diff, h_form, a_form, motivation]
        Returns: confidence_score (0.0 to 1.0), best_action (0: Home, 1: Draw, 2: Away)
        """
        try:
            X = np.array([features])
            probs = self.model.predict_proba(X)[0]
            best_action = np.argmax(probs)
            confidence = float(np.max(probs))
            return confidence, int(best_action)
        except Exception as e:
            print(f"❌ NN Prediction Error: {e}")
            return 0.5, 1

    def predict_proba(self, features):
        """
        Returns standardized 1X2 probabilities (p_home, p_draw, p_away)
        Sorted specifically for the ensemble.
        """
        try:
            X = np.array([features])
            probs = self.model.predict_proba(X)[0]
            # Assumes model mapping: 0=Home Favor, 1=Neutral/Fade, 2=Away Favor
            # We map this to (Home, Draw/Neutral, Away)
            return float(probs[0]), float(probs[1]), float(probs[2])
        except Exception as e:
            return 0.33, 0.33, 0.34

    def train_on_batch(self, X_train, y_train):
        """
        Online learning or batch update
        """
        try:
            self.model.partial_fit(X_train, y_train)
            with open(NN_MODEL_PATH, "wb") as f:
                pickle.dump(self.model, f)
            print("🧠 NN Engine: Model updated and saved.")
        except Exception as e:
            print(f"❌ NN Training Error: {e}")

# Global instance
nn_engine = NNEngine()

