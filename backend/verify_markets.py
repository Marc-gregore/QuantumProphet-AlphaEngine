import json
import sys

def try_load(filename):
    for enc in ['utf-8', 'utf-16', 'latin-1']:
        try:
            with open(filename, encoding=enc) as f:
                content = f.read().strip()
                if not content: continue
                return json.loads(content)
        except:
            continue
    return None

data = try_load('matches_test.json')
if not data:
    print("Empty or invalid data")
    sys.exit(0)

if isinstance(data, dict):
    if 'analysed' in data: # some variants use 'analyzed' or 'analysed'
        matches_list = [data]
    else:
        matches_list = data.get('matches', []) if isinstance(data.get('matches'), list) else []
else:
    matches_list = data

# Find first analyzed match
m = next((item for item in matches_list if item.get('analyzed')), None)

if not m:
    print("No analyzed matches found in data.")
    if matches_list:
        m = matches_list[0]
        print(f"Falling back to first match (ID: {m.get('id')}, Analyzed: {m.get('analyzed')})")
    else:
        sys.exit(0)

try:
    print(f"Match: {m.get('home_team')} vs {m.get('away_team')}")
    print(f"Corners (O/U 9.5): {m.get('corners', {}).get('over_9_5')} / {m.get('corners', {}).get('under_9_5')}")
    print(f"Goals (O/U 4.5): {m.get('over45')} / {m.get('under45')}")
    print(f"Goals (O/U 5.5): {m.get('over55')} / {m.get('under55')}")
    odds = m.get('odds', {})
    print(f"Odds Keys: {list(odds.keys())}")
    print(f"Odds Check (U 4.5/5.5): {odds.get('under45')} / {odds.get('under55')}")
except Exception as e:
    print(f"Error detail: {e}")

