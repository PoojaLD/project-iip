# create_admin.py
import sqlite3
from werkzeug.security import generate_password_hash
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "inspection_insight.db")

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# ensure table exists
cur.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL,
    status TEXT DEFAULT 'approved',
    is_active INTEGER DEFAULT 1,
    full_name TEXT,
    email TEXT,
    work_address TEXT,
    gov_proof TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
)
""")

# check if admin exists
cur.execute("SELECT id FROM users WHERE role='admin'")
admin = cur.fetchone()

if admin:
    print("✅ Admin already exists")
else:
    cur.execute("""
        INSERT INTO users
        (username, password_hash, role, status, is_active, full_name)
        VALUES (?, ?, 'admin', 'approved', 1, ?)
    """, (
        "admin",
        generate_password_hash("Admin@123"),
        "System Administrator"
    ))
    conn.commit()
    print("✅ Admin created successfully")

conn.close()
