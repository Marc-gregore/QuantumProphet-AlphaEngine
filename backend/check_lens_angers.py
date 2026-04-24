import sqlite3
import json

db_path = './valuebet_cache.db'
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("--- Teams ---")
cursor.execute("SELECT id, name FROM teams WHERE name LIKE '%Lens%' OR name LIKE '%Angers%'")
teams = cursor.fetchall()
team_ids = []
for t in teams:
    print(t)
    team_ids.append(t[0])

if len(team_ids) >= 2:
    print("\n--- Fixtures ---")
    placeholders = ', '.join(['?'] * len(team_ids))
    cursor.execute(f"SELECT * FROM fixtures_results WHERE home_id IN ({placeholders}) AND away_id IN ({placeholders})", team_ids)
    fixtures = cursor.fetchall()
    for f in fixtures:
        print(f)

print("\n--- Odds Cache (Recent) ---")
# Search for the terms in the raw JSON response
cursor.execute("SELECT endpoint, timestamp, response FROM api_cache WHERE response LIKE '%Lens%' AND response LIKE '%Angers%' ORDER BY timestamp DESC LIMIT 3")
rows = cursor.fetchall()
for row in rows:
    print(f"Endpoint: {row[0]} | Time: {row[1]}")
    # print(row[2][:200]) # Sample


conn.close()

