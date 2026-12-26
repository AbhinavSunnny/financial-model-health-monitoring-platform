"""
Phase 11 load tests for the Financial Model Health Monitoring Platform.

Default class (ReadOnlyMonitoringUser) exercises read-only endpoints.
PredictionInferenceUser is opt-in because each POST /predict call creates
a permanent audit-history record in the configured SQLite database.
"""
from locust import HttpUser, between, task


class ReadOnlyMonitoringUser(HttpUser):
    """Low-impact read-only workload for health and monitoring endpoints."""

    wait_time = between(1.0, 2.5)

    @task(4)
    def health(self):
        with self.client.get("/health", name="/health", catch_response=True) as response:
            if response.status_code != 200:
                response.failure(f"Health endpoint returned HTTP {response.status_code}")
                return
            try:
                body = response.json()
            except ValueError:
                response.failure("Health endpoint did not return valid JSON")
                return
            if body.get("status") != "healthy":
                response.failure(f"API health status is {body.get('status')!r}")
            else:
                response.success()

    @task(3)
    def prediction_history(self):
        with self.client.get(
            "/predictions?limit=100",
            name="/predictions?limit=100",
            catch_response=True,
        ) as response:
            if response.status_code != 200:
                response.failure(f"Prediction history returned HTTP {response.status_code}")
                return
            try:
                body = response.json()
                if not isinstance(body.get("records"), list):
                    raise ValueError("records is not a list")
            except (ValueError, AttributeError):
                response.failure("Prediction history response has an unexpected format")
            else:
                response.success()

    @task(2)
    def monitoring_summary(self):
        with self.client.get(
            "/monitoring/summary?limit=100",
            name="/monitoring/summary",
            catch_response=True,
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Monitoring summary returned HTTP {response.status_code}")

    @task(2)
    def data_quality(self):
        with self.client.get(
            "/monitoring/data-quality?limit=100",
            name="/monitoring/data-quality",
            catch_response=True,
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Data quality endpoint returned HTTP {response.status_code}")

    @task(1)
    def drift(self):
        with self.client.get(
            "/monitoring/drift?limit=100",
            name="/monitoring/drift",
            catch_response=True,
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Drift endpoint returned HTTP {response.status_code}")

    @task(1)
    def prometheus_metrics(self):
        with self.client.get("/metrics", name="/metrics", catch_response=True) as response:
            if response.status_code == 200 and (
                "http_requests_total" in response.text or "http_request_duration_seconds" in response.text
            ):
                response.success()
            elif response.status_code != 200:
                response.failure(f"Metrics endpoint returned HTTP {response.status_code}")
            else:
                response.failure("Metrics response did not contain expected request metrics")


class PredictionInferenceUser(HttpUser):
    """
    Optional inference workload.

    WARNING: Every successful request writes one row to the prediction audit
    database. Use only with test data / a backed-up or separate database.
    """

    wait_time = between(2.0, 4.0)

    sample_payload = {
        "LIMIT_BAL": 200000.0,
        "PAY_0": 1,
        "PAY_2": 0,
        "PAY_3": 0,
        "PAY_4": 0,
        "PAY_5": 0,
        "PAY_6": 0,
        "BILL_AMT1": 50000.0,
        "BILL_AMT2": 48000.0,
        "BILL_AMT3": 45000.0,
        "BILL_AMT4": 42000.0,
        "BILL_AMT5": 40000.0,
        "BILL_AMT6": 38000.0,
        "PAY_AMT1": 5000.0,
        "PAY_AMT2": 4000.0,
        "PAY_AMT3": 3500.0,
        "PAY_AMT4": 3000.0,
        "PAY_AMT5": 2500.0,
        "PAY_AMT6": 2000.0,
    }

    @task
    def predict(self):
        with self.client.post(
            "/predict",
            json=self.sample_payload,
            name="/predict",
            catch_response=True,
        ) as response:
            if response.status_code != 200:
                response.failure(f"Prediction endpoint returned HTTP {response.status_code}")
                return
            try:
                body = response.json()
                required = {
                    "request_id",
                    "prediction",
                    "default_probability",
                    "model_name",
                    "timestamp",
                }
                if not required.issubset(body):
                    raise ValueError("Required response fields are missing")
            except (ValueError, AttributeError):
                response.failure("Prediction response has an unexpected format")
            else:
                response.success()
