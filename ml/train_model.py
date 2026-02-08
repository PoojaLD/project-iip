import sqlite3
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import LabelEncoder
import joblib

# ================= DATABASE =================
DB_NAME = "../inspection_insight.db"

conn = sqlite3.connect(DB_NAME)

query = """
SELECT
    inspection_type,
    district,
    food_hygiene,
    water_hygiene,
    staff_hygiene,
    place_cleanliness,
    status
FROM inspections
WHERE status IN ('approved', 'rejected')
"""

df = pd.read_sql(query, conn)
conn.close()

# ================= PREPROCESS =================
label_enc = LabelEncoder()

df["inspection_type"] = label_enc.fit_transform(df["inspection_type"])
df["district"] = label_enc.fit_transform(df["district"])
df["status"] = df["status"].map({"approved": 1, "rejected": 0})

X = df.drop("status", axis=1)
y = df["status"]

# ================= TRAIN =================
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

model = LogisticRegression(max_iter=1000)
model.fit(X_train, y_train)

# ================= SAVE MODEL =================
joblib.dump(model, "model.pkl")
joblib.dump(label_enc, "encoder.pkl")

print("✅ ML model trained and saved successfully")
