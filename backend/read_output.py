
import os

filepath = "liverpool_alert_log.txt"
with open("final_readable.txt", "w", encoding="utf-8") as out:
    if os.path.exists(filepath):
        for enc in ['utf-16', 'latin-1']:
            try:
                with open(filepath, "r", encoding=enc) as f:
                    content = f.read()
                    out.write(content)
                break
            except: pass
    else:
        out.write("File not found")

