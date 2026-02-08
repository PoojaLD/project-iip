import sqlite3

DB_NAME = "inspection_insight.db"

conn = sqlite3.connect(DB_NAME)
cur = conn.cursor()

try:
    cur.execute("ALTER TABLE users ADD COLUMN status TEXT DEFAULT 'approved'")
    print("✅ status column added successfully")
except sqlite3.OperationalError as e:
    print("⚠", e)

conn.commit()
conn.close()
