import sys, pickle
import pandas as pd

sys.path.insert(0, 'backend')

df = pd.read_csv('backend/ml_dataset.csv')
df['drop_home'] = 0.0
df['drop_away'] = 0.0
if 'xg_diff' not in df.columns:
    df['xg_diff'] = df['home_xg'] - df['away_xg']

features = [
    'home_form', 'away_form', 'home_avg_gf', 'away_avg_gf',
    'home_avg_ga', 'away_avg_ga', 'home_xg', 'away_xg',
    'xg_diff', 'home_shots_target', 'away_shots_target',
    'elo_diff', 'drop_home', 'drop_away'
]
X = df[features]

with open('backend/xgboost_model.pkl', 'rb') as f:
    model = pickle.load(f)

probs = model.predict_proba(X)
print("Model classes:", getattr(model, 'classes_', 'N/A'))
print(f"\nSample predictions (first 10):")

edge_bets = 0
for i in range(min(10, len(df))):
    p_away = probs[i][0]
    p_draw = probs[i][1]
    p_home = probs[i][2]
    oh = float(df.iloc[i]['odds_home'])
    oa = float(df.iloc[i]['odds_away'])
    edge_h = p_home * oh
    edge_a = p_away * oa
    flag = "BET!" if edge_h > 1.05 or edge_a > 1.05 else ""
    if edge_h > 1.05 or edge_a > 1.05:
        edge_bets += 1
    print(f"  [{i}] P({p_away:.2f}/{p_draw:.2f}/{p_home:.2f}) odds({oh:.2f}/{oa:.2f}) edge_h={edge_h:.3f} edge_a={edge_a:.3f} {flag}")

# Count how many would be bet across whole dataset
total_bets = sum(
    1 for i in range(len(df))
    if (probs[i][2] * float(df.iloc[i]['odds_home']) > 1.05 and probs[i][2] > 0.45)
    or (probs[i][0] * float(df.iloc[i]['odds_away']) > 1.05 and probs[i][0] > 0.40)
)
print(f"\nTotal bets found across all {len(df)} rows: {total_bets}")

