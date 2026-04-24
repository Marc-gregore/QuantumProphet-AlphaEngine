import sqlite3
import os

db_path = './steamer_data.db'
if os.path.exists(db_path):
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = c.fetchall()
    print(f"Tables: {tables}")
    for table in tables:
        t_name = table[0]
        c.execute(f"SELECT COUNT(*) FROM {t_name}")
        print(f"Table {t_name} Count: {c.fetchone()[0]}")
    conn.close()
else:
    print("DB not found")

