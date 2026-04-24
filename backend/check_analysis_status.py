import requests
import json

url = "https://valuebet-backend.onrender.com/api/matches"
response = requests.get(url)
data = response.json()

matches = data.get("matches", [])
total = len(matches)
analyzed = [m for m in matches if m.get("analyzed") == True]
analyzed_count = len(analyzed)

print(f"Total matches: {total}")
print(f"Analyzed matches: {analyzed_count}")
print(f"Progress data: {data.get('progress')}")

if analyzed_count > 0:
    print(f"First analyzed match: {analyzed[0]['home_team']} vs {analyzed[0]['away_team']}")
