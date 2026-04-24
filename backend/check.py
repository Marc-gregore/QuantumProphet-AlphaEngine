import requests
try:
    res = requests.get('http://localhost:8000/api/matches').json()
    print("STATUS:", res.get("status"))
    print("PROGRESS:", res.get("progress"))
    print("MATCHES COUNT:", len(res.get("matches", [])))
except Exception as e:
    print("Error:", e)
