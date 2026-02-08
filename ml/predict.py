# ml/predict.py

"""
ML Prediction Module
--------------------
This module is FUTURE-READY.
Currently returns rule-based prediction.
Later it will load trained ML models.
"""

def predict_inspection(data):
    """
    Input example:
    {
        food_hygiene: 80,
        water_hygiene: 70,
        staff_hygiene: 75,
        place_cleanliness: 85
    }
    """

    # --- SAFE DEFAULTS ---
    food = int(data.get("food_hygiene", 0))
    water = int(data.get("water_hygiene", 0))
    staff = int(data.get("staff_hygiene", 0))
    place = int(data.get("place_cleanliness", 0))

    avg_score = (food + water + staff + place) / 4

    # --- TEMPORARY LOGIC (REPLACED BY ML LATER) ---
    if avg_score >= 70:
        prediction = "Approved"
        confidence = round(avg_score / 100, 2)
    else:
        prediction = "Rejected"
        confidence = round((100 - avg_score) / 100, 2)

    return {
        "prediction": prediction,
        "confidence": confidence,
        "model": "Rule-based (ML-ready)"
    }
