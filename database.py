# database.py
import sqlite3
import os
from werkzeug.security import generate_password_hash

# ===============================
# ABSOLUTE DATABASE PATH (SAFE)
# ===============================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "inspection_insight.db")


# ===============================
# CONNECTION HANDLER
# ===============================
def get_connection():
    conn = sqlite3.connect(DB_NAME, timeout=30)
    conn.row_factory = sqlite3.Row

    # Stability & performance (SAFE)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")

    return conn


# ===============================
# DATABASE INITIALIZATION
# ===============================
def ensure_database():
    print("📦 Using database:", DB_NAME)

    conn = get_connection()
    cur = conn.cursor()

    # =====================================================
    # USERS TABLE (INCLUDES GOV PROOF & FULL PROFILE)
    # =====================================================
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,

        role TEXT NOT NULL CHECK (
            role IN ('admin', 'officer', 'inspector', 'gov')
        ),

        status TEXT DEFAULT 'pending' CHECK (
            status IN ('pending', 'approved')
        ),

        is_active INTEGER DEFAULT 1 CHECK (is_active IN (0,1)),

        full_name TEXT,
        email TEXT,
        work_address TEXT,
        gov_proof TEXT,

        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cur.execute("CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_users_role ON users(role)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_users_status ON users(status)")

    # =====================================================
    # INSPECTIONS TABLE (CASE-SAFE DISTRICT)
    # =====================================================
    cur.execute("""
    CREATE TABLE IF NOT EXISTS inspections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,

        inspection_type TEXT NOT NULL,
        inspector_id INTEGER NOT NULL,

        inspection_datetime TEXT NOT NULL,

        district TEXT NOT NULL COLLATE NOCASE,
        city TEXT NOT NULL,
        address TEXT NOT NULL,

        food_hygiene INTEGER CHECK (food_hygiene BETWEEN 0 AND 100),
        water_hygiene INTEGER CHECK (water_hygiene BETWEEN 0 AND 100),
        staff_hygiene INTEGER CHECK (staff_hygiene BETWEEN 0 AND 100),
        place_cleanliness INTEGER CHECK (place_cleanliness BETWEEN 0 AND 100),

        documents TEXT,

        status TEXT DEFAULT 'pending' CHECK (
            status IN ('pending', 'approved', 'rejected')
        ),

        officer_feedback TEXT,

        created_at TEXT DEFAULT CURRENT_TIMESTAMP,

        FOREIGN KEY (inspector_id)
            REFERENCES users(id)
            ON DELETE CASCADE
    )
    """)

    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_inspections_district_nocase
        ON inspections(district COLLATE NOCASE)
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_inspections_status ON inspections(status)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_inspections_type ON inspections(inspection_type)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_inspections_created ON inspections(created_at)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_inspections_inspector ON inspections(inspector_id)")

    # =====================================================
    # DISTRICT SCHEMES (DISTRICT + CITY + SCHEME LEVEL)
    # =====================================================
    cur.execute("""
    CREATE TABLE IF NOT EXISTS district_schemes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,

        district TEXT NOT NULL COLLATE NOCASE,
        city TEXT COLLATE NOCASE,

        scheme_name TEXT NOT NULL,

        status TEXT NOT NULL CHECK (
            status IN ('approved', 'inactive')
        ),

        approved_by INTEGER,
        approved_at TEXT DEFAULT CURRENT_TIMESTAMP,

        UNIQUE (district, city, scheme_name),

        FOREIGN KEY (approved_by)
            REFERENCES users(id)
            ON DELETE SET NULL
    )
    """)

    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_schemes_district_city
        ON district_schemes(district COLLATE NOCASE, city COLLATE NOCASE)
    """)
    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_schemes_status
        ON district_schemes(status)
    """)

    # =====================================================
    # DISTRICT RISK (ML)
    # =====================================================
    cur.execute("""
    CREATE TABLE IF NOT EXISTS district_risk (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        district TEXT UNIQUE NOT NULL COLLATE NOCASE,
        risk_score REAL CHECK (risk_score BETWEEN 0 AND 200),
        risk_level TEXT CHECK (
            risk_level IN ('low', 'medium', 'high')
        ),
        calculated_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_risk_district_nocase
        ON district_risk(district COLLATE NOCASE)
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_risk_level ON district_risk(risk_level)")
        # =====================================================
    # DEFAULT ADMIN CREATION (ONLY IF NO USERS EXIST)
    # =====================================================
    cur.execute("SELECT COUNT(*) FROM users")
    user_count = cur.fetchone()[0]

    if user_count == 0:
        cur.execute("""
        INSERT INTO users (
            username,
            password_hash,
            role,
            status,
            is_active,
            full_name,
            email
        )
        VALUES (?, ?, 'admin', 'approved', 1, ?, ?)
        """, (
            "admin",
            generate_password_hash("admin123"),
            "System Administrator",
            "admin@inspection.gov"
        ))

        print("👑 Default admin created → username: admin | password: admin123")


    conn.commit()
    conn.close()

    print("✅ Database schema ready | stable | ML-ready")
