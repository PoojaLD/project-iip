import joblib
import numpy as np

MODEL_PATH = "ml/risk_model.pkl"
FEATURES = [
    "cleanliness",
    "water_quality",
    "waste_management",
    "pests",
    "staff_hygiene"
]

ENCODE = {
    "cleanliness": {"good": 0, "average": 1, "poor": 2},
    "water_quality": {"safe": 0, "unsafe": 2},
    "waste_management": {"proper": 0, "poor": 2},
    "pests": {"no": 0, "yes": 2},
    "staff_hygiene": {"good": 0, "poor": 2},
}

def load_model():
    model = joblib.load(MODEL_PATH)
    return model, FEATURES

def _encode(form_data):
    return np.array([
        ENCODE[f].get(form_data.get(f), 0)
        for f in FEATURES
    ]).reshape(1, -1)

def predict_risk_ml(form_data):
    model, _ = load_model()
    X = _encode(form_data)

    pred = model.predict(X)[0]
    score = int(model.predict_proba(X).max() * 100)

    risk_map = {0: "Low", 1: "Medium", 2: "High"}

    return {
        "risk": risk_map[pred],
        "score": score
    }

def get_feature_importance():
    model, features = load_model()

    if hasattr(model, "feature_importances_"):
        return dict(zip(features, model.feature_importances_))
    elif hasattr(model, "coef_"):
        return dict(zip(features, abs(model.coef_[0])))
    else:
        return {}
