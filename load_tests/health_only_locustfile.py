from locust import HttpUser, task, constant

class HealthOnlyUser(HttpUser):
    wait_time = constant(1)

    @task
    def health_check(self):
        with self.client.get(
            "/health",
            name="/health",
            catch_response=True
        ) as response:

            if response.status_code != 200:
                response.failure(
                    f"Health check returned HTTP {response.status_code}"
                )
                return

            try:
                body = response.json()
            except ValueError:
                response.failure("Invalid health response JSON")
                return

            if body.get("status") != "healthy":
                response.failure("API is not healthy")
            elif body.get("database_status") != "healthy":
                response.failure("Database is not healthy")
            else:
                response.success()
