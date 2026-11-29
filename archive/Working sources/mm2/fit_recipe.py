from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

BASE = ["log_amount", "new_payee", "cap_fraction", "velocity_fraction",
        "registration_days", "provenance_missing"]
HISTORY = ["log_recency_days", "log_recipient_count", "log_amount_ratio"]
CATEGORIES = ["merchant_category", "session_mode"]

def fit_arm(train, calibration, use_history):
    numeric = BASE + (HISTORY if use_history else [])
    prep = ColumnTransformer([
        ("continuous", make_pipeline(
            SimpleImputer(strategy="median", add_indicator=True,
                          keep_empty_features=True), StandardScaler()), numeric),
        ("discrete", make_pipeline(SimpleImputer(strategy="constant",
                      fill_value="unknown"), OneHotEncoder(handle_unknown="ignore")),
         CATEGORIES)])
    model = make_pipeline(prep, LogisticRegression(C=1, max_iter=1000))
    model.fit(train, train["adverse"])
    logits = model.decision_function(calibration).reshape(-1, 1)
    calibration_model = LogisticRegression(C=1, max_iter=1000)
    calibration_model.fit(logits, calibration["adverse"])
    if list(model.classes_) != [0, 1] or calibration_model.coef_[0, 0] <= 0:
        raise ValueError("Risk arm failed its calibration release check")
    return model, calibration_model

def adverse_probability(arm, records):
    model, calibration = arm
    return calibration.predict_proba(model.decision_function(records).reshape(-1, 1))[:, 1]
