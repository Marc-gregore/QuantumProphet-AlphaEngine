
import os
import sys
import json
from datetime import datetime, timezone

# Ensure backend path is included
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from main import fetch_data_job, DATA_STORE, to_native

output_file = "sync_output.txt"

with open(output_file, "w", encoding="utf-8") as out:
    out.write("Starting manual force sync and alert check...\n")
    try:
        fetch_data_job()
        
        out.write("\n--- DATA STORE SUMMARY ---\n")
        out.write(f"Total Matches: {len(DATA_STORE['matches'])}\n")
        out.write(f"Analyzed Matches: {len(DATA_STORE['analyzed_cache'])}\n")

        found_liverpool = False
        for m in DATA_STORE['matches']:
            if 'Liverpool' in m.get('home_team', '') or 'Liverpool' in m.get('away_team', ''):
                out.write(f"Found Liverpool match: {m['home_team']} vs {m['away_team']}\n")
                out.write(f"Fixture ID: {m.get('id')}\n")
                out.write(f"Status: {m.get('status')}\n")
                
                # Check if it's in analyzed cache
                fid = str(m.get('id'))
                if fid in DATA_STORE['analyzed_cache']:
                    out.write(f"Analysis Data: {json.dumps(to_native(DATA_STORE['analyzed_cache'][fid]), indent=2)}\n")
                else:
                    out.write("NOT YET ANALYZED IN CACHE.\n")
                found_liverpool = True
                
        if not found_liverpool:
            out.write("Liverpool match NOT found in DATA_STORE after sync.\n")
    except Exception as e:
        out.write(f"Error: {e}\n")

