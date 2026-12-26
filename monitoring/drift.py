"""Data-quality and PSI drift monitoring for the UCI credit-default model."""
from pathlib import Path
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BASELINE_PATH = PROJECT_ROOT / "data" / "uci_credit_card_baseline.csv"
TARGET_COLUMN = "default payment next month"
FEATURE_COLUMNS = [
    "LIMIT_BAL", "PAY_0", "PAY_2", "PAY_3", "PAY_4", "PAY_5", "PAY_6",
    "BILL_AMT1", "BILL_AMT2", "BILL_AMT3", "BILL_AMT4", "BILL_AMT5",
    "BILL_AMT6", "PAY_AMT1", "PAY_AMT2", "PAY_AMT3", "PAY_AMT4",
    "PAY_AMT5", "PAY_AMT6",
]
PSI_WARNING_THRESHOLD = 0.20
MINIMUM_SAMPLE_SIZE = 100
MINIMUM_DISTINCT_PROFILES = 30

def load_baseline(path=BASELINE_PATH):
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"UCI baseline not found: {path}")
    frame = pd.read_csv(path)
    missing = [c for c in FEATURE_COLUMNS if c not in frame.columns]
    if missing:
        raise ValueError(f"Baseline missing columns: {missing}")
    return frame[FEATURE_COLUMNS].copy()

def _psi(expected, actual, bins=10):
    expected = pd.to_numeric(expected, errors="coerce").dropna().astype(float)
    actual = pd.to_numeric(actual, errors="coerce").dropna().astype(float)
    if expected.empty or actual.empty:
        return 0.0
    edges = np.unique(np.quantile(expected, np.linspace(0, 1, bins + 1)))
    if len(edges) < 3:
        low, high = float(expected.min()), float(expected.max())
        if low == high:
            low, high = low - 0.5, high + 0.5
        edges = np.linspace(low, high, 3)
    else:
        edges[0], edges[-1] = -np.inf, np.inf
    e = np.histogram(expected, bins=edges)[0].astype(float)
    a = np.histogram(actual, bins=edges)[0].astype(float)
    ep = np.clip(e / e.sum(), 1e-6, None)
    ap = np.clip(a / a.sum(), 1e-6, None)
    return float(np.sum((ap - ep) * np.log(ap / ep)))

def assess_data_quality(records):
    if not records:
        return {"status": "no_data", "records_checked": 0,
                "issue_count": 0, "issues": []}
    issues = []
    for index, record in enumerate(records):
        inputs = record.get("input", {})
        missing = [c for c in FEATURE_COLUMNS if c not in inputs or inputs[c] is None]
        if missing:
            issues.append({"record": index, "issue": "missing_features", "fields": missing})
            continue
        try:
            values = {c: float(inputs[c]) for c in FEATURE_COLUMNS}
            invalid = [c for c, value in values.items() if not np.isfinite(value)]
            if invalid:
                issues.append({"record": index, "issue": "non_finite_features", "fields": invalid})
            if values["LIMIT_BAL"] < 0:
                issues.append({"record": index, "issue": "negative_credit_limit"})
            for c in FEATURE_COLUMNS[1:7]:
                if values[c] not in range(-2, 9):
                    issues.append({"record": index, "issue": "repayment_status_out_of_range", "field": c})
            for c in FEATURE_COLUMNS[13:19]:
                if values[c] < 0:
                    issues.append({"record": index, "issue": "negative_payment_amount", "field": c})
        except (TypeError, ValueError, OverflowError):
            issues.append({"record": index, "issue": "non_numeric_feature"})
    return {"status": "passed" if not issues else "warning",
            "records_checked": len(records), "issue_count": len(issues),
            "issues": issues[:50], "truncated": len(issues) > 50}

def load_baseline_target():
    frame = pd.read_csv(BASELINE_PATH)
    if TARGET_COLUMN not in frame.columns:
        return pd.Series(dtype=float)
    return pd.to_numeric(frame[TARGET_COLUMN], errors="coerce").dropna()

def _distinct_profile_count(frame):
    """Count distinct feature profiles after stable numeric normalization."""
    if frame.empty:
        return 0
    normalized = frame.reindex(columns=FEATURE_COLUMNS).apply(
        pd.to_numeric, errors="coerce"
    ).round(6)
    return int(len(normalized.drop_duplicates()))


def assess_drift(records, baseline=None):
    """Assess feature drift only when the sample is large and diverse enough.

    This is a conservative monitoring gate, not a statistical guarantee. A
    representative, time-bounded production sample is still required before
    interpreting PSI as evidence of population change.
    """
    if not records:
        return {
            "status": "no_data", "records_checked": 0,
            "distinct_profiles": 0,
            "minimum_sample_size": MINIMUM_SAMPLE_SIZE,
            "minimum_distinct_profiles": MINIMUM_DISTINCT_PROFILES,
            "message": "Make predictions before drift can be evaluated.",
            "features": {},
        }

    recent = pd.DataFrame([r.get("input", {}) for r in records])
    distinct_profiles = _distinct_profile_count(recent)
    sample_count = len(recent)
    if sample_count < MINIMUM_SAMPLE_SIZE or distinct_profiles < MINIMUM_DISTINCT_PROFILES:
        reasons = []
        if sample_count < MINIMUM_SAMPLE_SIZE:
            reasons.append(f"at least {MINIMUM_SAMPLE_SIZE} records are required")
        if distinct_profiles < MINIMUM_DISTINCT_PROFILES:
            reasons.append(f"at least {MINIMUM_DISTINCT_PROFILES} distinct input profiles are required")
        return {
            "status": "insufficient_data",
            "records_checked": sample_count,
            "distinct_profiles": distinct_profiles,
            "minimum_sample_size": MINIMUM_SAMPLE_SIZE,
            "minimum_distinct_profiles": MINIMUM_DISTINCT_PROFILES,
            "message": "Drift not evaluated: " + " and ".join(reasons) + ".",
            "features": {},
        }

    if baseline is None:
        baseline = load_baseline()
    missing = [column for column in FEATURE_COLUMNS if column not in recent or column not in baseline]
    if missing:
        raise ValueError(f"Drift data is missing required features: {missing}")

    results, drifted = {}, []
    for column in FEATURE_COLUMNS:
        score = _psi(baseline[column], recent[column])
        status = "drift_detected" if score >= PSI_WARNING_THRESHOLD else "stable"
        results[column] = {
            "psi": round(score, 6),
            "status": status,
            "threshold": PSI_WARNING_THRESHOLD,
        }
        if status == "drift_detected":
            drifted.append(column)

    preds = [int(r["prediction"]) for r in records if r.get("prediction") is not None]
    pred_rate = sum(preds) / len(preds) if preds else None
    target = load_baseline_target()
    baseline_rate = float(target.mean()) if not target.empty else None
    return {
        "status": "drift_detected" if drifted else "stable",
        "records_checked": sample_count,
        "distinct_profiles": distinct_profiles,
        "minimum_sample_size": MINIMUM_SAMPLE_SIZE,
        "minimum_distinct_profiles": MINIMUM_DISTINCT_PROFILES,
        "psi_threshold": PSI_WARNING_THRESHOLD,
        "drifted_features": drifted,
        "features": results,
        "recent_default_prediction_rate": round(pred_rate, 6) if pred_rate is not None else None,
        "baseline_default_rate": round(baseline_rate, 6) if baseline_rate is not None else None,
        "prediction_rate_note": "Predicted default rate is descriptive; it is not observed model accuracy.",
        "interpretation_note": "PSI is a screening signal. Confirm data representativeness, time window, and upstream changes before treating it as a production incident.",
    }
