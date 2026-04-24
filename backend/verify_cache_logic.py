import db
import json
from datetime import datetime, timezone

fixture_id = "test_fixture_123"
dummy_data = {
    "id": fixture_id,
    "home_team": "Test Team A",
    "away_team": "Test Team B",
    "score_prediction": "2-1",
    "timestamp": datetime.now(timezone.utc).isoformat()
}

print(f"Testing persistence for fixture {fixture_id}...")

# 1. Save
db.set_analysis_cache(fixture_id, dummy_data, ttl_hours=1)
print("Saved to persistent cache.")

# 2. Retrieve
retrieved = db.get_analysis_cache(fixture_id)
if retrieved and retrieved["id"] == fixture_id:
    print("SUCCESS: Retrieved data matches original.")
    print(json.dumps(retrieved, indent=2))
else:
    print("FAILURE: Could not retrieve valid data from cache.")

# 3. Test expiry (logic check)
import sqlite3
conn = sqlite3.connect(db.DB_PATH)
cursor = conn.cursor()
cursor.execute("SELECT expires_at FROM analysis_cache WHERE fixture_id = ?", (fixture_id,))
expires_at = cursor.fetchone()[0]
conn.close()
print(f"Cache expires at: {expires_at}")
