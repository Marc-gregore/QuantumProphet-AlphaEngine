
import os
import sys
import json
import traceback
from datetime import datetime, timezone

# Ensure backend path is included
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from main import fetch_data_job, DATA_STORE, to_native

output_file = "sync_debug.txt"

with open(output_file, "w", encoding="utf-8") as out:
    out.write("DEBUG SYNC START\n")
    try:
        # Check if is_loading blocks us
        if DATA_STORE.get("is_loading", False):
            out.write("ALREADY LOADING. Force clearing...\n")
            DATA_STORE["is_loading"] = False
            
        fetch_data_job()
        
        out.write(f"Matches found: {len(DATA_STORE['matches'])}\n")
        for m in DATA_STORE['matches']:
            out.write(f" - {m.get('teams', {}).get('home', {}).get('name')} vs {m.get('teams', {}).get('away', {}).get('name')}\n")
            
    except Exception:
        traceback.print_exc(file=out)

out.write("DEBUG SYNC END\n")

