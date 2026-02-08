import sqlite3
from werkzeug.security import generate_password_hash

DB_NAME = "inspection_insight.db"

conn = sqlite3.connect(DB_NAME)
cur = conn.cursor()

users = [
    ("officer1", generate_password_hash("officer@123"), "health_officer"),
    ("inspector1", generate_password_hash("inspector@123"), "inspector"),
    ("gov1", generate_password_hash("gov@123"), "gov"),
]

cur.executemany("""
    INSERT INTO users (username, password_hash, role)
    VALUES (?, ?, ?)
""", users)

conn.commit()
conn.close()

print("✅ Users created successfully")
