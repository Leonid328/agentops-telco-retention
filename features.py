from pathlib import Path

ROOT = Path(__file__).resolve().parent

CATEGORICAL = [
    "gender",
    "Partner",
    "Dependents",
    "PhoneService",
    "MultipleLines",
    "InternetService",
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
    "Contract",
    "PaperlessBilling",
    "PaymentMethod",
]
NUMERIC = ["tenure", "MonthlyCharges", "TotalCharges", "SeniorCitizen"]

PRICE_PER_1K_TOKENS = 0.03
BASE_HARD_STOP_USD = 0.15
HIGH_RISK = 0.60
HIGH_RISK_BUDGET_USD = 0.50
LOW_RISK_BUDGET_USD = 0.05
MAX_DISCOUNT_FOR_LOW_RISK = 0.20
MAX_FREE_MONTHS = 3
MAX_BONUS_USD = 500
ALLOWED_SEARCH_HOSTS = {"help.telco.example", "status.telco.example"}
