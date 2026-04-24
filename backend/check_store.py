
import os
import requests

# Query the backend for matches but also check the DATA_STORE status
res = requests.get("http://localhost:8000/api/matches")
print(f"API Matches response: {res.status_code}")
print(f"Content: {res.text[:500]}")

# Try to get the progress from the backend
# We don't have a direct DATA_STORE export endpoint, so we rely on what api/matches returns
# which shows progress in the wrapper.

