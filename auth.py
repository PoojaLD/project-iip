from werkzeug.security import check_password_hash
import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "inspection_insight.db")


def get_user(username, password):
    conn = sqlite3.connect(DB_NAME, timeout=30)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cur.execute("""
        SELECT id, username, password_hash,
               role, status, is_active,
               full_name, email, created_at
        FROM users
        WHERE username = ?
    """, (username,))

    user = cur.fetchone()
    conn.close()

    # ❌ User not found
    if not user:
        return {"error": "invalid"}

    # ❌ Wrong password
    if not check_password_hash(user["password_hash"], password):
        return {"error": "invalid"}

    # 🚫 Deactivated account
    if user["is_active"] == 0:
        return {"error": "inactive"}

    # ⏳ Pending approval (non-admin only)
    if user["role"] != "admin" and user["status"] != "approved":
        return {"error": "pending"}

    # ✅ LOGIN SUCCESS
    return {
        "id": user["id"],
        "username": user["username"],
        "role": user["role"],
        "status": user["status"],
        "is_active": user["is_active"],
        "full_name": user["full_name"],
        "email": user["email"],
        "created_at": user["created_at"]
    }
