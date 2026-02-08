import sqlite3
import pandas as pd
import joblib
import os
from sklearn.ensemble import RandomForestClassifier

# ================= BASE DIR FIX =================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "..", "inspection_insight.db")
MODEL_PATH = os.path.join(BASE_DIR, "risk_model.pkl")

# ================= TRAIN FUNCTION (NEW, REQUIRED) =================
def retrain_model():
    # Connect DB
    conn = sqlite3.connect(DB_PATH)

    df = pd.read_sql("""
        SELECT
            food_hygiene,
            water_hygiene,
            staff_hygiene,
            place_cleanliness
        FROM inspections
        WHERE food_hygiene IS NOT NULL
    """, conn)

    conn.close()

    # Safety check
    if df.empty:
        raise Exception("No inspection data available for training")

    # Create risk labels
    def label_risk(row):
        avg = row.mean()
        if avg >= 7:
            return 0   # Low
        elif avg >= 4:
            return 1   # Medium
        else:
            return 2   # High

    df["risk"] = df.apply(label_risk, axis=1)

    X = df.drop("risk", axis=1)
    y = df["risk"]

    # Train model
    model = RandomForestClassifier(
        n_estimators=100,
        random_state=42
    )
    model.fit(X, y)

    # Save model
    joblib.dump(model, MODEL_PATH)

    print("✅ ML Risk Model Trained & Saved")


# ================= SCRIPT ENTRY POINT =================
if __name__ == "__main__":
    retrain_model()
