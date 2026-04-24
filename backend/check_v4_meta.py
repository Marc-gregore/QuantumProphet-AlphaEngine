import pickle
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "xgboost_model.pkl")

with open(MODEL_PATH, "rb") as f:
    bundle = pickle.load(f)

print(f"📊 Model V4 Details:")
print(f"   Accuracy: {bundle.get('accuracy', 0)*100:.2f}%")
print(f"   Precision H: {bundle.get('precision_h', 0)*100:.2f}%")
print(f"   Precision A: {bundle.get('precision_a', 0)*100:.2f}%")
print(f"   Elite Threshold: {bundle.get('elite_threshold', 0):.4f}")
print(f"   Features: {bundle.get('features')}")

