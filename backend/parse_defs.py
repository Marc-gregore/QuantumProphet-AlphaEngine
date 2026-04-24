
import os

filepath = "defs_list.txt"
with open("defs_result.txt", "w", encoding="utf-8") as out:
    for enc in ['utf-16', 'latin-1']:
        try:
            with open(filepath, "r", encoding=enc) as f:
                for line in f:
                    # Look for functions between 1500 and 2200
                    try:
                        line_num = int(line.split(":")[0])
                        if 600 < line_num < 2300:
                            out.write(line)
                    except: pass
            break
        except: pass

