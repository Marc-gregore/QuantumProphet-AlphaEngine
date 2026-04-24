import json
import traceback
import sys

# Ensure UTF-8 output
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

from backend.main import run_standard_analysis, fetch_fixture_data_from_db

try:
    fix = fetch_fixture_data_from_db(1294862)  # Use a valid fixture ID
    if fix:
        print("Fixture found. Running analysis...")
        res = run_standard_analysis(fix)
        print("Analysis successful.")
        with open("success.json", "w", encoding="utf-8") as f:
            f.write(json.dumps(res, default=str))
    else:
        print("Fixture not found.")
except Exception as e:
    with open("err_trace.txt", "w", encoding="utf-8") as f:
        f.write(traceback.format_exc())
    print("Analysis failed. Traceback written to err_trace.txt")
