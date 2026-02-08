import sqlite3
import json
import numpy as np
import joblib

from sklearn.metrics import (
    confusion_matrix,
    accuracy_score,
    classification_report
)

DB_NAME = "inspection_insight.db"
MODEL_PATH = "ml/model.pkl"

RISK_MAP = {
    "Low": 0,
    "Medium": 1,
    "High": 2
}
INV_RISK_MAP = {v: k for k, v in RISK_MAP.items()}


def evaluate():
    # Load trained model
    model, feature_names = joblib.load(MODEL_PATH)

    # Load inspection data
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("""
        SELECT data_json, risk_level
        FROM inspection_records
        WHERE risk_level IS NOT NULL
    """).fetchall()
    conn.close()

    if len(rows) < 5:
        return {"error": "Not enough data for evaluation"}

    X = []
    y_true = []

    for r in rows:
        data = json.loads(r["data_json"])
        X.append([int(data.get(f, 0)) for f in feature_names])
        y_true.append(RISK_MAP[r["risk_level"]])

    X = np.array(X)
    y_true = np.array(y_true)

    y_pred = model.predict(X)

    # Metrics
    cm = confusion_matrix(y_true, y_pred)
    acc = accuracy_score(y_true, y_pred)
    report = classification_report(
        y_true,
        y_pred,
        target_names=["Low", "Medium", "High"],
        output_dict=True
    )

    return {
        "accuracy": round(acc * 100, 2),
        "confusion_matrix": cm.tolist(),
        "report": report
    }
