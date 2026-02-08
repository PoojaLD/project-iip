from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash, jsonify
)
from flask_cors import CORS
import os
from functools import wraps

from auth import get_user
from database import ensure_database, get_connection

# ================= ML IMPORTS =================
import joblib
import numpy as np

# ================= CONFIG =================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")

MODEL_PATH = os.path.join(BASE_DIR, "ml", "risk_model.pkl")
FEATURE_PATH = os.path.join(BASE_DIR, "ml", "model_features.pkl")

# ================= INSPECTION TYPES (GLOBAL CONSTANT) =================
INSPECTION_TYPES = {
    "restaurant": "Restaurant Inspection",
    "phc": "Primary Health Centre Inspection",
    "cinema": "Cinema Hall Inspection",
    "swimming_pool": "Swimming Pool Inspection",
    "construction": "Construction / Site Inspection",
    "safety": "Safety Inspection",
    "compliance": "Compliance Inspection",
    "property": "Property Inspection",
    "maintenance": "Maintenance Inspection",
    "psc": "Port State Control (PSC)",
    "legal_metrology": "Legal Metrology Inspection"
}

# ================= APP =================
app = Flask(__name__)
app.secret_key = "inspection_secret_key"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

CORS(app, supports_credentials=True)
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
ensure_database()

# ================= LOAD ML MODEL (SAFE) =================
if os.path.exists(MODEL_PATH):
    risk_model = joblib.load(MODEL_PATH)
else:
    risk_model = None

model_features = [
    "food_hygiene",
    "water_hygiene",
    "staff_hygiene",
    "place_cleanliness"
]

# ================= CONTEXT =================
@app.context_processor
def inject_user():
    return {"user": session.get("user")}

# ================= DECORATOR =================
def login_required_view(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        return func(*args, **kwargs)
    return wrapper

# ================= LOGIN =================
@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = get_user(
            request.form.get("username", "").strip(),
            request.form.get("password", "")
        )
        if not user or user.get("error"):
            return render_template(
                "login.html",
                error="Invalid login or account not approved"
            )
        session["user"] = user
        return redirect(url_for("dashboard"))
    return render_template("login.html")
# ================= REGISTER =================
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        from werkzeug.security import generate_password_hash
        from werkzeug.utils import secure_filename

        password_hash = generate_password_hash(request.form.get("password"))

        # 🔹 Handle file upload
        file = request.files.get("gov_proof")
        filename = None

        if file and file.filename:
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

        conn = get_connection()
        conn.execute("""
            INSERT INTO users (
                username,
                password_hash,
                role,
                status,
                is_active,
                full_name,
                email,
                work_address,
                gov_proof
            )
            VALUES (?, ?, ?, 'pending', 1, ?, ?, ?, ?)
        """, (
            request.form.get("username"),
            password_hash,
            request.form.get("role"),
            request.form.get("full_name"),
            request.form.get("email"),
            request.form.get("work_address"),
            filename
        ))
        conn.commit()
        conn.close()

        flash("Registration submitted. Await admin approval.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ================= ADMIN DASHBOARD =================
@app.route("/admin/dashboard")
@login_required_view
def admin_dashboard():
    if session["user"]["role"] != "admin":
        return redirect(url_for("dashboard"))

    return render_template("admin/admin_dashboard.html")


# ================= DASHBOARD ROUTER =================
@app.route("/dashboard")
@login_required_view
def dashboard():
    role = session["user"]["role"]
    return redirect(url_for({
        "admin": "admin_dashboard",
        "inspector": "inspector_dashboard",
        "officer": "officer_dashboard",
        "gov": "gov_dashboard"
    }[role]))


    if session["user"]["role"] != "admin":
       return redirect(url_for("dashboard"))

# ================= ADMIN =================
@app.route("/admin/users")
@login_required_view
def admin_users():
    if session["user"]["role"] != "admin":
        return redirect(url_for("dashboard"))

    search = request.args.get("search", "").strip()
    conn = get_connection()

    if search:
        users = conn.execute("""
            SELECT id, username, full_name, email,
                   role, status, is_active,
                   work_address, gov_proof
            FROM users
            WHERE username LIKE ?
               OR full_name LIKE ?
               OR email LIKE ?
               OR role LIKE ?
        """, (
            f"%{search}%",
            f"%{search}%",
            f"%{search}%",
            f"%{search}%"
        )).fetchall()
    else:
        users = conn.execute("""
            SELECT id, username, full_name, email,
                   role, status, is_active,
                   work_address, gov_proof
            FROM users
        """).fetchall()

    conn.close()
    return render_template("admin/users.html", users=users)

@app.route("/admin/user/<int:user_id>/approve", methods=["POST"])
@login_required_view
def approve_user(user_id):
    conn = get_connection()
    conn.execute("""
        UPDATE users SET status='approved', is_active=1 WHERE id=?
    """, (user_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("admin_users"))

@app.route("/admin/user/<int:user_id>/deactivate", methods=["POST"])
@login_required_view
def deactivate_user(user_id):
    conn = get_connection()
    conn.execute("""
        UPDATE users
        SET is_active = CASE WHEN is_active=1 THEN 0 ELSE 1 END
        WHERE id=?
    """, (user_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("admin_users"))
@app.route("/admin/user/<int:user_id>/delete", methods=["POST"])
@login_required_view
def delete_user(user_id):
    if session["user"]["role"] != "admin":
        return redirect(url_for("dashboard"))

    conn = get_connection()
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()

    flash("User deleted successfully", "success")
    return redirect(url_for("admin_users"))

# ================= ML RETRAIN =================
@app.route("/admin/retrain-ml", methods=["POST"])
@login_required_view
def retrain_ml_model():
    if session["user"]["role"] != "admin":
        return jsonify({"error": "Unauthorized"}), 403

    conn = get_connection()
    rows = conn.execute("""
        SELECT food_hygiene, water_hygiene,
               staff_hygiene, place_cleanliness, status
        FROM inspections
        WHERE status IN ('approved','rejected')
    """).fetchall()
    conn.close()

    if len(rows) < 5:
        return jsonify({"error": "Not enough data"}), 400

    X, y = [], []
    for r in rows:
        X.append([
            int(r["food_hygiene"]),
            int(r["water_hygiene"]),
            int(r["staff_hygiene"]),
            int(r["place_cleanliness"])
        ])
        y.append(0 if r["status"] == "approved" else 1)

    from sklearn.ensemble import RandomForestClassifier
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(np.array(X), np.array(y))

    os.makedirs(os.path.join(BASE_DIR, "ml"), exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    joblib.dump(model_features, FEATURE_PATH)

    flash("Risk model retrained successfully", "success")
    return redirect(url_for("admin_users"))


# ================= INSPECTOR =================
@app.route("/inspector/dashboard")
@login_required_view
def inspector_dashboard():
    return render_template("inspector/dashboard.html")

@app.route("/inspector/inspection/<inspection_slug>", methods=["GET", "POST"])
@login_required_view
def inspection_form(inspection_slug):
    
    from datetime import datetime  # ✅ REQUIRED FIX (ONLY THIS LINE)

    if session["user"]["role"] != "inspector":
        return redirect(url_for("dashboard"))

    if inspection_slug not in INSPECTION_TYPES:
        flash("Invalid inspection type", "error")
        return redirect(url_for("inspector_dashboard"))

    if request.method == "POST":
        conn = get_connection()
        from datetime import datetime
        inspection_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # ✅ HANDLE DOCUMENT UPLOADS
        files = request.files.getlist("documents")
        saved_docs = []

        from werkzeug.utils import secure_filename

        for file in files:
            if file and file.filename:
                fname = secure_filename(file.filename)
                file.save(os.path.join(app.config["UPLOAD_FOLDER"], fname))
                saved_docs.append(fname)

        documents = ",".join(saved_docs) if saved_docs else None
        
# ==================================================
        conn.execute("""
            INSERT INTO inspections (
                inspection_type,
                inspector_id,
                inspection_datetime,
                district,
                city,
                address,
                food_hygiene,
                water_hygiene,
                staff_hygiene,
                place_cleanliness,
                documents,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending')
        """, (
            INSPECTION_TYPES[inspection_slug],
            session["user"]["id"],
            inspection_time,
            request.form.get("district"),
            request.form.get("city"),
            request.form.get("address"),
            request.form.get("food_hygiene"),
            request.form.get("water_hygiene"),
            request.form.get("staff_hygiene"),
            request.form.get("place_cleanliness"),
            documents
        ))
        conn.commit()
        conn.close()

        flash("Inspection submitted successfully", "success")
        return redirect(url_for("inspector_dashboard"))
    
    
    current_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    return render_template(
    "inspector/inspection_form.html",
    inspection_type=INSPECTION_TYPES[inspection_slug],
    current_datetime=current_datetime
    )
@app.route("/inspector/rejected")
@login_required_view
def inspector_rejected_inspections():

    if session["user"]["role"] != "inspector":
        return redirect(url_for("dashboard"))

    conn = get_connection()
    inspections = conn.execute("""
        SELECT *
        FROM inspections
        WHERE status = 'rejected'
          AND inspector_id = ?
        ORDER BY inspection_datetime DESC
    """, (session["user"]["id"],)).fetchall()
    conn.close()

    return render_template(
        "inspector/rejected.html",
        inspections=inspections
    )
@app.context_processor
def inspector_notifications():
    if "user" in session and session["user"]["role"] == "inspector":
        conn = get_connection()
        count = conn.execute("""
            SELECT COUNT(*) FROM inspections
            WHERE status='rejected'
              AND inspector_id=?
        """, (session["user"]["id"],)).fetchone()[0]
        conn.close()
        return {"rejected_count": count}
    return {}


# ================= OFFICER =================
@app.route("/officer/dashboard")
@login_required_view
def officer_dashboard():
    return render_template("officer/dashboard.html")
@app.route("/officer/inspection/<int:inspection_id>/feedback", methods=["POST"])
@login_required_view
def save_officer_feedback(inspection_id):

    if session["user"]["role"] != "officer":
        return redirect(url_for("dashboard"))

    feedback = request.form.get("officer_feedback")


    conn = get_connection()
    conn.execute("""
        UPDATE inspections
        SET officer_feedback = ?, status = 'rejected'
        WHERE id = ?
    """, (feedback, inspection_id))
    conn.commit()
    conn.close()

    flash("Inspection rejected with feedback", "success")
    return redirect(url_for("officer_review"))

# ================= UPDATE REJECTED FEEDBACK =================
@app.route("/officer/inspection/<int:inspection_id>/update-feedback", methods=["POST"])
@login_required_view
def update_officer_feedback(inspection_id):
    if session["user"]["role"] != "officer":
        return redirect(url_for("dashboard"))

    feedback = request.form.get("officer_feedback")

    conn = get_connection()
    conn.execute("""
        UPDATE inspections
        SET officer_feedback = ?
        WHERE id = ?
    """, (feedback, inspection_id))
    conn.commit()
    conn.close()

    flash("Feedback updated successfully", "success")
    return redirect(url_for("officer_feedback"))

# ================= OFFICER APPROVE INSPECTION =================
@app.route("/officer/inspection/<int:inspection_id>/approve", methods=["POST"])
@login_required_view
def officer_approve_inspection(inspection_id):

    if session["user"]["role"] != "officer":
        return redirect(url_for("dashboard"))

    conn = get_connection()
    conn.execute(
        "UPDATE inspections SET status='approved' WHERE id=?",
        (inspection_id,)
    )
    conn.commit()
    conn.close()

    flash("Inspection approved successfully", "success")
    return redirect(url_for("officer_review"))

# ================= OFFICER DELETE INSPECTION =================
@app.route("/officer/inspection/<int:inspection_id>/delete", methods=["POST"])
@login_required_view
def officer_delete_inspection(inspection_id):

    if session["user"]["role"] != "officer":
        return redirect(url_for("dashboard"))

    conn = get_connection()
    conn.execute("DELETE FROM inspections WHERE id = ?", (inspection_id,))
    conn.commit()
    conn.close()

    flash("Inspection deleted successfully", "success")
    return redirect(url_for("officer_review"))

@app.route("/officer/review")
@login_required_view
def officer_review():
    conn = get_connection()
    inspections = conn.execute("""
        SELECT inspections.*, users.full_name AS inspector_name
        FROM inspections
        JOIN users ON users.id = inspections.inspector_id
        WHERE inspections.status IN ('pending', 'approved')
        ORDER BY inspections.inspection_datetime DESC
    """).fetchall()
    conn.close()

    return render_template("officer/review.html", inspections=inspections)
@app.route("/officer/oversight")
@login_required_view
def officer_oversight():
    conn = get_connection()
    data = conn.execute("""
        SELECT
            LOWER(TRIM(district)) AS district,
            COUNT(id) AS total,
            SUM(CASE WHEN status = 'approved' THEN 1 ELSE 0 END) AS approved,
            SUM(CASE WHEN status = 'rejected' THEN 1 ELSE 0 END) AS rejected,
            SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) AS pending
        FROM inspections
        WHERE district IS NOT NULL AND TRIM(district) != ''
        GROUP BY LOWER(TRIM(district))
        ORDER BY LOWER(TRIM(district))
    """).fetchall()
    conn.close()

    return render_template("officer/oversight.html", data=data)


@app.route("/officer/feedback")
@login_required_view
def officer_feedback():
    conn = get_connection()
    inspections = conn.execute("""
        SELECT inspections.*, users.full_name AS inspector_name
        FROM inspections
        JOIN users ON users.id = inspections.inspector_id
        WHERE inspections.status = 'rejected'
        ORDER BY inspections.inspection_datetime DESC
    """).fetchall()
    conn.close()

    return render_template("officer/feedback.html", inspections=inspections)


# ================= GOVERNMENT =================
@app.route("/gov/dashboard")
@login_required_view
def gov_dashboard():
    return render_template("gov/dashboard.html")
# ================= REAL ML RISK API (GOV) =================
@app.route("/gov/district/risk")
@login_required_view
def gov_district_risk():

    if session["user"]["role"] not in ["gov", "government"]:
        return jsonify([])

    conn = get_connection()

    rows = conn.execute("""
        SELECT
            TRIM(district) AS district,
            food_hygiene,
            water_hygiene,
            staff_hygiene,
            place_cleanliness
        FROM inspections
        WHERE district IS NOT NULL
          AND TRIM(district) != ''
    """).fetchall()

    conn.close()

    district_scores = {}

    # collect scores per district
    for r in rows:
        district = r["district"].strip().title()

        score = (
            r["food_hygiene"] +
            r["water_hygiene"] +
            r["staff_hygiene"] +
            r["place_cleanliness"]
        ) / 4  # scale to 0–100

        district_scores.setdefault(district, []).append(score)

    results = []

    for district, scores in district_scores.items():
        avg_score = round(sum(scores) / len(scores), 2)

        if avg_score >= 70:
            risk = "Low"
        elif avg_score >= 40:
            risk = "Medium"
        else:
            risk = "High"

        results.append({
            "district": district,   # EXACT match with frontend
            "score": avg_score,
            "risk": risk
        })

    print("✅ GOV RISK DATA:", results)

    return jsonify(results)


# ================= DISTRICTS API =================
@app.route("/api/districts/karnataka")
@login_required_view
def get_karnataka_districts():
    return jsonify([
        "Bengaluru Urban","Bengaluru Rural","Mysuru","Mandya","Tumakuru","Hassan",
        "Chamarajanagar","Kodagu","Dakshina Kannada","Udupi","Shivamogga",
        "Chikkamagaluru","Ballari","Belagavi","Vijayapura","Bagalkot","Dharwad",
        "Gadag","Haveri","Koppal","Raichur","Yadgir","Kalaburagi","Bidar",
        "Chitradurga","Davangere","Kolar","Chikkaballapur","Ramanagara"
    ])

# ================= DISTRICT ANALYTICS =================
@app.route("/officer/district/analytics/<path:district>")
@login_required_view
def officer_district_analytics(district):

    if session["user"]["role"] not in ["officer", "gov"]:
        return jsonify([])

    # ✅ Normalize incoming district
    district = district.strip().lower()

    conn = get_connection()

    rows = conn.execute("""
    SELECT
        inspection_datetime,
        food_hygiene,
        water_hygiene,
        staff_hygiene,
        place_cleanliness,
        status
    FROM inspections
    WHERE LOWER(TRIM(district)) = LOWER(TRIM(?))
    ORDER BY inspection_datetime
""", (district,)).fetchall()



    conn.close()

    return jsonify([dict(r) for r in rows])
@app.route("/officer/schemes")
@login_required_view
def officer_schemes():

    if session["user"]["role"] != "officer":
        return redirect(url_for("dashboard"))

    conn = get_connection()
    schemes = conn.execute("""
        SELECT *
        FROM district_schemes
        ORDER BY district, city, scheme_name
    """).fetchall()
    conn.close()

    return render_template("officer/schemes.html", schemes=schemes)
@app.route("/officer/schemes/update", methods=["POST"])
@login_required_view
def update_schemes():

    if session["user"]["role"] != "officer":
        return redirect(url_for("dashboard"))

    selected = request.form.getlist("scheme_ids")

    conn = get_connection()

    # 1️⃣ Deactivate ALL schemes first (district-level logic)
    conn.execute("""
        UPDATE district_schemes
        SET status = 'inactive',
            approved_by = NULL,
            approved_at = NULL
    """)

    # 2️⃣ Activate only selected schemes
    for sid in selected:
        conn.execute("""
            UPDATE district_schemes
            SET status = 'approved',
                approved_by = ?,
                approved_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (session["user"]["id"], sid))

    conn.commit()
    conn.close()

    flash("Schemes updated successfully", "success")
    return redirect(url_for("officer_schemes"))

@app.route("/officer/schemes/update-district", methods=["POST"])
@login_required_view
def update_scheme_by_district():

    if session["user"]["role"] != "officer":
        return jsonify({"message": "Unauthorized"}), 403

    data = request.get_json()
    district = data.get("district")
    action = data.get("action")

    if not district or action not in ["approved", "inactive"]:
        return jsonify({"message": "Invalid request"}), 400

    conn = get_connection()

    if action == "approved":
        conn.execute("""
            UPDATE district_schemes
            SET status = 'approved',
                approved_by = ?,
                approved_at = CURRENT_TIMESTAMP
            WHERE district = ?
        """, (session["user"]["id"], district))
    else:
        conn.execute("""
            UPDATE district_schemes
            SET status = 'inactive',
                approved_by = NULL,
                approved_at = NULL
            WHERE district = ?
        """, (district,))

    conn.commit()
    conn.close()

    return jsonify({
        "message": f"Schemes for {district} updated successfully"
    })


# ================= RUN =================
if __name__ == "__main__":
    print(app.url_map)
    app.run(debug=True, use_reloader=False)