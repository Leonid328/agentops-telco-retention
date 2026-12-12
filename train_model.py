#!/usr/bin/env python3
"""Train the churn model used by get_customer_churn_risk."""

from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from features import CATEGORICAL, NUMERIC, ROOT


def main() -> None:
    frame = pd.read_csv(ROOT / "telco_churn.csv")
    frame["TotalCharges"] = pd.to_numeric(frame["TotalCharges"], errors="coerce").fillna(0)
    features = frame[NUMERIC + CATEGORICAL]
    target = (frame["Churn"] == "Yes").astype(int)
    model = Pipeline(
        [
            (
                "prep",
                ColumnTransformer(
                    [
                        ("num", StandardScaler(), NUMERIC),
                        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
                    ]
                ),
            ),
            ("clf", RandomForestClassifier(n_estimators=80, random_state=42)),
        ]
    )
    model.fit(features, target)
    out = Path("models")
    out.mkdir(exist_ok=True)
    joblib.dump(model, out / "churn_model.pkl")
    print(f"trained rows={len(frame)} positive_rate={float(target.mean()):.3f}")


if __name__ == "__main__":
    main()
