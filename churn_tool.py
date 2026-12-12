"""get_customer_churn_risk: one customer from the telco table, scored by the saved model."""

import pandas as pd

from features import CATEGORICAL, NUMERIC, ROOT

_FRAME = None
_MODEL = None


def _load():
    global _FRAME, _MODEL
    if _FRAME is None:
        import joblib

        frame = pd.read_csv(ROOT / "telco_churn.csv")
        frame["TotalCharges"] = pd.to_numeric(frame["TotalCharges"], errors="coerce").fillna(0)
        _FRAME = frame.set_index("customerID")
        _MODEL = joblib.load(ROOT / "models" / "churn_model.pkl")
    return _FRAME, _MODEL


def get_customer_churn_risk(customer_id):
    frame, model = _load()
    if customer_id not in frame.index:
        raise KeyError(customer_id)
    row = frame.loc[customer_id]
    features = row[NUMERIC + CATEGORICAL].to_frame().T
    risk = float(model.predict_proba(features)[0, 1])
    return {
        "customer_id": customer_id,
        "risk": round(risk, 4),
        "contract": str(row["Contract"]),
        "tenure": int(row["tenure"]),
        "internet": str(row["InternetService"]),
        "monthly": float(row["MonthlyCharges"]),
    }
