"""Train a Random Forest model using the UCI credit card default dataset."""

from pathlib import Path
import json

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
    classification_report,
)
from sklearn.model_selection import train_test_split

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_PATH = PROJECT_ROOT / "data" / "uci_credit_card.xls"
MODEL_DIR = PROJECT_ROOT / "ml" / "models"

MODEL_PATH = MODEL_DIR / "uci_credit_default_random_forest.joblib"
METRICS_PATH = PROJECT_ROOT / "ml" / "uci_evaluation_results.json"

TARGET_COLUMN = "default payment next month"

FEATURE_COLUMNS = [
    "LIMIT_BAL",
    "PAY_0",
    "PAY_2",
    "PAY_3",
    "PAY_4",
    "PAY_5",
    "PAY_6",
    "BILL_AMT1",
    "BILL_AMT2",
    "BILL_AMT3",
    "BILL_AMT4",
    "BILL_AMT5",
    "BILL_AMT6",
    "PAY_AMT1",
    "PAY_AMT2",
    "PAY_AMT3",
    "PAY_AMT4",
    "PAY_AMT5",
    "PAY_AMT6",
]


def train_model():
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")

    print("Loading UCI credit card dataset...")

    df = pd.read_excel(DATA_PATH, header=1)

    required_columns = FEATURE_COLUMNS + [TARGET_COLUMN]
    missing_columns = [
        col for col in required_columns if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(f"Missing columns: {missing_columns}")

    df = df[required_columns].copy()

    if df.isnull().any().any():
        raise ValueError("Dataset contains missing values.")

    if not set(df[TARGET_COLUMN].unique()).issubset({0, 1}):
        raise ValueError("Target must contain only 0 and 1.")

    X = df[FEATURE_COLUMNS]
    y = df[TARGET_COLUMN].astype(int)

    print(f"Dataset rows: {len(df)}")
    print(f"Features: {len(FEATURE_COLUMNS)}")
    print(f"Default distribution: {y.value_counts().to_dict()}")

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y,
    )

    print("Training Random Forest model...")

    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=10,
        random_state=42,
        class_weight="balanced",
        n_jobs=-1,
    )

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)
    probabilities = model.predict_proba(X_test)[:, 1]

    results = {
        "dataset": "uci_credit_card.xls",
        "dataset_type": "public_historical_research_data",
        "dataset_rows": int(len(df)),
        "model": "RandomForestClassifier",
        "random_state": 42,
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "feature_count": len(FEATURE_COLUMNS),
        "features": FEATURE_COLUMNS,
        "accuracy": float(accuracy_score(y_test, predictions)),
        "precision": float(
            precision_score(y_test, predictions, zero_division=0)
        ),
        "recall": float(
            recall_score(y_test, predictions, zero_division=0)
        ),
        "f1_score": float(
            f1_score(y_test, predictions, zero_division=0)
        ),
        "roc_auc": float(roc_auc_score(y_test, probabilities)),
        "confusion_matrix": confusion_matrix(
            y_test, predictions, labels=[0, 1]
        ).tolist(),
        "classification_report": classification_report(
            y_test,
            predictions,
            output_dict=True,
            zero_division=0,
        ),
    }

    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    joblib.dump(model, MODEL_PATH)

    METRICS_PATH.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8",
    )

    print("\nTRAINING COMPLETED")
    print(json.dumps(results, indent=2))
    print(f"\nModel saved: {MODEL_PATH}")
    print(f"Evaluation saved: {METRICS_PATH}")

    return results


if __name__ == "__main__":
    train_model()
