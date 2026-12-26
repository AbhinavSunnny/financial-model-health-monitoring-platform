"""Controlled failure-injection and recovery tests for Phase 10."""
import sqlite3

from fastapi.testclient import TestClient

from app import database, main

SAMPLE = {
    "LIMIT_BAL": 200000,
    "PAY_0": 1, "PAY_2": 0, "PAY_3": 0, "PAY_4": 0, "PAY_5": 0, "PAY_6": 0,
    "BILL_AMT1": 50000, "BILL_AMT2": 48000, "BILL_AMT3": 45000,
    "BILL_AMT4": 42000, "BILL_AMT5": 40000, "BILL_AMT6": 38000,
    "PAY_AMT1": 5000, "PAY_AMT2": 4000, "PAY_AMT3": 3500,
    "PAY_AMT4": 3000, "PAY_AMT5": 2500, "PAY_AMT6": 2000,
}


def use_test_database(monkeypatch, tmp_path):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "phase10_test.db")


def test_health_reports_database_unavailable(monkeypatch, tmp_path):
    use_test_database(monkeypatch, tmp_path)

    def unavailable_connection():
        raise sqlite3.OperationalError("simulated database outage")

    monkeypatch.setattr(main, "get_connection", unavailable_connection)
    with TestClient(main.app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "degraded"
    assert body["database_status"] == "unavailable"
    assert body["model_artifact_available"] is True


def test_missing_model_returns_service_unavailable(monkeypatch, tmp_path):
    use_test_database(monkeypatch, tmp_path)
    monkeypatch.setattr(main, "MODEL_PATH", tmp_path / "missing-model.joblib")
    monkeypatch.setattr(main, "_model", None)

    with TestClient(main.app) as client:
        response = client.post("/predict", json=SAMPLE)

    assert response.status_code == 503
    assert response.json()["detail"] == "Trained UCI model is unavailable."


def test_prediction_storage_failure_returns_controlled_error(monkeypatch, tmp_path):
    use_test_database(monkeypatch, tmp_path)

    def fail_save(*args, **kwargs):
        raise sqlite3.OperationalError("simulated write failure")

    monkeypatch.setattr(main, "save_prediction", fail_save)
    with TestClient(main.app) as client:
        response = client.post("/predict", json=SAMPLE)

    assert response.status_code == 500
    assert response.json()["detail"] == "Prediction could not be completed."
    assert response.headers.get("X-Request-ID")


def test_model_inference_failure_returns_controlled_error(monkeypatch, tmp_path):
    use_test_database(monkeypatch, tmp_path)

    class BrokenModel:
        def predict(self, frame):
            raise RuntimeError("simulated inference failure")

    monkeypatch.setattr(main, "get_model", lambda: BrokenModel())
    with TestClient(main.app) as client:
        response = client.post("/predict", json=SAMPLE)

    assert response.status_code == 500
    assert response.json()["detail"] == "Prediction could not be completed."


def test_service_recovers_after_model_failure(monkeypatch, tmp_path):
    use_test_database(monkeypatch, tmp_path)
    original_model_path = main.MODEL_PATH
    monkeypatch.setattr(main, "MODEL_PATH", tmp_path / "temporarily-missing.joblib")
    monkeypatch.setattr(main, "_model", None)

    with TestClient(main.app) as client:
        failed = client.post("/predict", json=SAMPLE)
        assert failed.status_code == 503

        monkeypatch.setattr(main, "MODEL_PATH", original_model_path)
        monkeypatch.setattr(main, "_model", None)
        recovered = client.post("/predict", json=SAMPLE)

    assert recovered.status_code == 200, recovered.text
    assert recovered.json()["prediction"] in (0, 1)
