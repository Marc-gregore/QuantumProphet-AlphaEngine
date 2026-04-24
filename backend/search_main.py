
import os

filepath = r".\main.py"
search_terms = ["def analyze_match"]

with open("search_output.txt", "w", encoding="utf-8") as out:
    for enc in ['utf-8', 'latin-1']:
        out.write(f"Trying encoding: {enc}\n")
        try:
            with open(filepath, "r", encoding=enc) as f:
                for i, line in enumerate(f, 1):
                    for term in search_terms:
                        if term in line:
                            out.write(f"Line {i} ({term}): {line.strip()}\n")
            out.write(f"Finish {enc}\n")
        except Exception as e:
            out.write(f"Failed {enc}: {e}\n")

