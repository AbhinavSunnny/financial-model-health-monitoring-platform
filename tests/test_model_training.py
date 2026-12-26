"""Tests for synthetic data generation and model training."""
import json

import joblib
import pandas as pd

from ml.generate_data import generate_dataset
from ml.train import train_model, FEATURE_COLUMNS


def test_dataset_generation_is_reproducible():
    first = generate_dataset(n_samples=200, random_state=7)
    second = generate_dataset(n_samples=200, random_state=7)
    pd.testing.assert_frame_equal(first, second)
    assert len(first) == 200
    assert set(first["default"].unique()).issubset({0, 1})


def test_dataset_has_expected_columns():
    df = generate_dataset(n_samples=200)
    assert list(df.columns) == [
        "customer_id", "age", "income", "credit_limit",
        "debt_ratio", "payment_delay_count", "default",
    ]


def test_model_training_saves_model_and_metrics(tmp_path):
    data_path = tmp_path / "synthetic.csv"
    model_path = tmp_path / "model.joblib"
    metrics_path = tmp_path / "metrics.json"

    generate_dataset(n_samples=500).to_csv(data_path, index=False)
    results = train_model(data_path, model_path, metrics_path)

    assert model_path.exists()
    assert metrics_path.exists()
    assert 0.0 <= results["accuracy"] <= 1.0
    assert 0.0 <= results["precision"] <= 1.0
    assert 0.0 <= results["recall"] <= 1.0
    assert 0.0 <= results["f1_score"] <= 1.0
    assert results["dataset_type"] == "synthetic"


def test_saved_model_can_predict(tmp_path):
    data_path = tmp_path / "synthetic.csv"
    model_path = tmp_path / "model.joblib"
    metrics_path = tmp_path / "metrics.json"

    df = generate_dataset(n_samples=500)
    df.to_csv(data_path, index=False)
    train_model(data_path, model_path, metrics_path)

    loaded_model = joblib.load(model_path)
    predictions = loaded_model.predict(df[FEATURE_COLUMNS].head(5))
    assert len(predictions) == 5
    assert set(predictions).issubset({0, 1})


def test_evaluation_json_is_valid(tmp_path):
    data_path = tmp_path / "synthetic.csv"
    metrics_path = tmp_path / "metrics.json"
    generate_dataset(n_samples=500).to_csv(data_path, index=False)

    train_model(data_path, tmp_path / "model.joblib", metrics_path)
    saved_metrics = json.loads(metrics_path.read_text())
    assert "confusion_matrix" in saved_metrics
    assert saved_metrics["model"] == "RandomForestClassifier"
