from fastapi.testclient import TestClient

from app.main import app


def test_health_probe_exports_service_dependency_gauges():
    with TestClient(app) as client:
        health = client.get("/health")
        metrics = client.get("/metrics")

    assert health.status_code == 200
    body = health.json()
    assert body["model_artifact_available"] is True
    assert body["database_status"] == "healthy"
    assert metrics.status_code == 200
    assert "financial_model_service_health 1.0" in metrics.text
    assert "financial_model_model_artifact_available 1.0" in metrics.text
    assert "financial_model_database_health 1.0" in metrics.text
