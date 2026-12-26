import json
import sqlite3
from fastapi.testclient import TestClient
from app import database
from app.main import app
from monitoring.drift import FEATURE_COLUMNS

SAMPLE = {
    "LIMIT_BAL": 200000,
    "PAY_0": 1, "PAY_2": 0, "PAY_3": 0, "PAY_4": 0, "PAY_5": 0, "PAY_6": 0,
    "BILL_AMT1": 50000, "BILL_AMT2": 48000, "BILL_AMT3": 45000,
    "BILL_AMT4": 42000, "BILL_AMT5": 40000, "BILL_AMT6": 38000,
    "PAY_AMT1": 5000, "PAY_AMT2": 4000, "PAY_AMT3": 3500,
    "PAY_AMT4": 3000, "PAY_AMT5": 2500, "PAY_AMT6": 2000,
}

def test_prediction_and_audit_record(tmp_path, monkeypatch):
    db_file = tmp_path / "test_predictions.db"
    monkeypatch.setattr(database, "DB_PATH", db_file)
    with TestClient(app) as client:
        response = client.post("/predict", json=SAMPLE)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["prediction"] in (0, 1)
    assert 0 <= body["default_probability"] <= 1
    assert body["model_name"] == "UCI_RandomForestClassifier"
    assert response.headers["X-Request-ID"] == body["request_id"]
    with sqlite3.connect(db_file) as connection:
        row = connection.execute(
            "SELECT request_id, input_json, prediction FROM prediction_audit"
        ).fetchone()
    assert row and row[0] == body["request_id"]
    assert json.loads(row[1]) == SAMPLE
    assert row[2] == body["prediction"]

def test_invalid_repayment_status_is_rejected():
    invalid = {**SAMPLE, "PAY_0": 12}
    with TestClient(app) as client:
        response = client.post("/predict", json=invalid)
    assert response.status_code == 422

def test_unknown_input_field_is_rejected():
    with TestClient(app) as client:
        response = client.post("/predict", json={**SAMPLE, "customer_name": "Example"})
    assert response.status_code == 422

def test_missing_feature_is_rejected():
    invalid = dict(SAMPLE)
    invalid.pop("PAY_AMT6")
    with TestClient(app) as client:
        response = client.post("/predict", json=invalid)
    assert response.status_code == 422

def test_health_and_metrics_endpoints():
    with TestClient(app) as client:
        health = client.get("/health")
        metrics = client.get("/metrics")
    assert health.status_code == 200
    assert health.json()["model_artifact_available"] is True
    assert "UCI" in health.json()["model_name"]
    assert metrics.status_code == 200
    assert "http_requests_total" in metrics.text


def test_prediction_history_endpoint_returns_saved_records(tmp_path, monkeypatch):
    db_file = tmp_path / "history.db"
    monkeypatch.setattr(database, "DB_PATH", db_file)
    with TestClient(app) as client:
        prediction = client.post("/predict", json=SAMPLE)
        assert prediction.status_code == 200, prediction.text
        request_id = prediction.json()["request_id"]
        history = client.get("/predictions?limit=10")
        filtered = client.get(f"/predictions?limit=10&request_id={request_id[:8]}")
    assert history.status_code == 200
    assert history.json()["count"] == 1
    assert history.json()["records"][0]["request_id"] == request_id
    assert history.json()["records"][0]["input"] == SAMPLE
    assert filtered.json()["count"] == 1


def test_prediction_history_rejects_invalid_limit():
    with TestClient(app) as client:
        response = client.get("/predictions?limit=0")
    assert response.status_code == 422
