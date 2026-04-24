import traceback
try:
    from backend.main import run_standard_analysis
    print("Import successful")
except Exception as e:
    with open("import_error.txt", "w", encoding="utf-8") as f:
        f.write(traceback.format_exc())
    print("Import failed, traceback written to import_error.txt")
