def calculate_risk_score(form_data):
    """
    Rule-based scoring (ML-ready)
    Each violation increases risk
    Score range: 0–100
    """

    score = 0

    # Hygiene
    if form_data.get("cleanliness") == "poor":
        score += 25
    elif form_data.get("cleanliness") == "average":
        score += 10

    # Water safety
    if form_data.get("water_quality") == "unsafe":
        score += 25

    # Waste disposal
    if form_data.get("waste_management") == "poor":
        score += 15

    # Pest control
    if form_data.get("pests") == "yes":
        score += 20

    # Staff hygiene
    if form_data.get("staff_hygiene") == "poor":
        score += 15

    return min(score, 100)


def classify_risk(score):
    """
    Convert numerical score to categorical risk
    """
    if score >= 60:
        return "High"
    elif score >= 30:
        return "Medium"
    else:
        return "Low"


# 🔥 NEW: Explainable AI (Feature Contribution)
def feature_contributions(form_data):
    """
    Returns how much each parameter contributed
    Used for ML visualizations (charts)
    """

    return {
        "Cleanliness": (
            25 if form_data.get("cleanliness") == "poor"
            else 10 if form_data.get("cleanliness") == "average"
            else 0
        ),

        "Water Quality": (
            25 if form_data.get("water_quality") == "unsafe" else 0
        ),

        "Waste Management": (
            15 if form_data.get("waste_management") == "poor" else 0
        ),

        "Pest Infestation": (
            20 if form_data.get("pests") == "yes" else 0
        ),

        "Staff Hygiene": (
            15 if form_data.get("staff_hygiene") == "poor" else 0
        )
    }
