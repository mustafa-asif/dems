"""
Train the disaster-type model used by the DEMS backend.

Same features and model as the winner in analysis.ipynb, trained on all of the data.
Run:    python train.py
Output: ../backend/app/model.joblib
"""
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split

RANDOM_STATE = 42
HERE = Path(__file__).parent
OUT = HERE.parent / "backend" / "app" / "model.joblib"


def features(lat, lng, month):
    """latitude, longitude, and month as a point on a circle (so December sits next to January)."""
    return np.column_stack([lat, lng, np.sin(2 * np.pi * month / 12), np.cos(2 * np.pi * month / 12)])


def make_model():
    return RandomForestClassifier(n_estimators=200, class_weight="balanced",
                                  random_state=RANDOM_STATE, n_jobs=-1)


df = pd.read_csv(HERE / "data" / "processed" / "disasters.csv", parse_dates=["date"])
X = features(df["latitude"], df["longitude"], df["date"].dt.month)
y = df["category"]

# Sanity check: same split as the notebook, should give the same macro F1 (~0.84)
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=y, random_state=RANDOM_STATE)
score = f1_score(y_te, make_model().fit(X_tr, y_tr).predict(X_te), average="macro")
print(f"held-out macro F1: {score:.3f}")

model = make_model().fit(X, y)
joblib.dump(model, OUT, compress=3)
print(f"saved {OUT} ({OUT.stat().st_size // 1024} KB)")
