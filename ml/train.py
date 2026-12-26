"""Train and evaluate a baseline Random Forest financial-risk model."""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split

from ml.data_validation import validate_dataframe
from ml.generate_data import DEFAULT_OUTPUT, generate_dataset

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = DEFAULT_OUTPUT
MODEL_DIR = PROJECT_ROOT / "ml" / "models"
MODEL_PATH = MODEL_DIR / "financial_risk_random_forest.joblib"
METRICS_PATH = PROJECT_ROOT / "ml" / "evaluation_results.json"

FEATURE_COLUMNS = [
    "age",
    "income",
    "credit_limit",
    "debt_ratio",
    "payment_delay_count",
]
REQUIRED_COLUMNS = ["customer_id", *FEATURE_COLUMNS, "default"]
EXPECTED_DTYPES = {
    "customer_id": "object",
    "age": "int64",
    "income": "int64",
    "credit_limit": "int64",
    "debt_ratio": "float64",
    "payment_delay_count": "int64",
    "default": "int64",
}


def train_model(
    data_path: str | Path = DATA_PATH,
    model_path: str | Path = MODEL_PATH,
    metrics_path: str | Path = METRICS_PATH,
) -> dict:
    """Validate data, train a model, save it, and return evaluation metrics."""
    data_path = Path(data_path)
    model_path = Path(model_path)
    metrics_path = Path(metrics_path)

    if not data_path.exists():
        if data_path == Path(DATA_PATH):
            data_path.parent.mkdir(parents=True, exist_ok=True)
            generate_dataset().to_csv(data_path, index=False)
        else:
            raise FileNotFoundError(f"Dataset not found: {data_path}")

    df = pd.read_csv(data_path)
    validation = validate_dataframe(
        df,
        required_columns=REQUIRED_COLUMNS,
        expected_dtypes=EXPECTED_DTYPES,
        target_column="default",
        valid_target_values=[0, 1],
    )
    if validation.get("status") != "passed":
        raise ValueError(f"Dataset validation failed: {validation}")

    X = df[FEATURE_COLUMNS]
    y = df["default"]
    if y.nunique() < 2:
        raise ValueError("Training requires both target classes (0 and 1).")

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y,
    )

    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=8,
        random_state=42,
        class_weight="balanced",
        n_jobs=-1,
    )
    model.fit(X_train, y_train)
    predictions = model.predict(X_test)

    results = {
        "dataset": "synthetic_financial_data.csv",
        "dataset_type": "synthetic",
        "model": "RandomForestClassifier",
        "random_state": 42,
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "accuracy": float(accuracy_score(y_test, predictions)),
        "precision": float(precision_score(y_test, predictions, zero_division=0)),
        "recall": float(recall_score(y_test, predictions, zero_division=0)),
        "f1_score": float(f1_score(y_test, predictions, zero_division=0)),
        "confusion_matrix": confusion_matrix(y_test, predictions, labels=[0, 1]).tolist(),
        "features": FEATURE_COLUMNS,
    }

    model_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_path)
    metrics_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


if __name__ == "__main__":
    metrics = train_model()
    print(json.dumps(metrics, indent=2))
    print(f"\nSaved model: {MODEL_PATH}")
    print(f"Saved evaluation: {METRICS_PATH}")
