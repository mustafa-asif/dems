"""Loads the Random Forest trained by ml/train.py and predicts disaster type."""
from pathlib import Path

import joblib
import numpy as np

model = joblib.load(Path(__file__).parent / "model.joblib")


def predict(latitude, longitude, month):
    """Probability of each disaster type at this place and month, most likely first."""
    # Same features as ml/train.py: lat, lng, month as sin/cos
    x = [[latitude, longitude, np.sin(2 * np.pi * month / 12), np.cos(2 * np.pi * month / 12)]]
    probs = model.predict_proba(x)[0]
    ranked = sorted(zip(model.classes_, probs), key=lambda p: p[1], reverse=True)
    return [{"category": c, "probability": round(float(p), 3)} for c, p in ranked]
