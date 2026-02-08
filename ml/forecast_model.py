import sqlite3
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import LabelEncoder
import joblib

DB = "inspection_insight.db"
MODEL_PATH = "ml/forecast_model.pkl"

def train_forecast_model():
    conn = sqlite3.connect(DB)

    df = pd.read_sql("""
        SELECT 
            f.district,
            f.facility_type,
            ir.score,
            ir.risk_level
        FROM inspection_records ir
        JOIN facilities f ON ir.facility_id = f.id
    """, conn)

    conn.close()

    if df.empty:
        return False

    # Encode categorical data
    le_district = LabelEncoder()
    le_facility = LabelEncoder()
    le_risk = LabelEncoder()

    df["district_enc"] = le_district.fit_transform(df["district"])
    df["facility_enc"] = le_facility.fit_transform(df["facility_type"])
    df["risk_enc"] = le_risk.fit_transform(df["risk_level"])

    X = df[["district_enc", "facility_enc", "score"]]
    y = df["risk_enc"]

    model = LogisticRegression(max_iter=500)
    model.fit(X, y)

    joblib.dump({
        "model": model,
        "district_encoder": le_district,
        "facility_encoder": le_facility,
        "risk_encoder": le_risk
    }, MODEL_PATH)

    return True

def predict_future_risk(district, facility_type, avg_score):
    bundle = joblib.load(MODEL_PATH)

    model = bundle["model"]
    le_district = bundle["district_encoder"]
    le_facility = bundle["facility_encoder"]
    le_risk = bundle["risk_encoder"]

    X = [[
        le_district.transform([district])[0],
        le_facility.transform([facility_type])[0],
        avg_score
    ]]

    pred = model.predict(X)[0]
    return le_risk.inverse_transform([pred])[0]
