# Phase 10 – Failure Simulation & Recovery Testing

## What this patch changes

- Extends `/health` to perform a lightweight SQLite connectivity check (`SELECT 1`).
- Adds `database_status` (`healthy` or `unavailable`) while retaining the existing `database` response field for dashboard compatibility.
- Reports overall service health as `degraded` if either the model artifact is missing or the database cannot be reached.
- Adds controlled failure-injection tests for database outage, missing model, prediction persistence failure, model inference failure, and recovery after restoring the model.

The patch does not delete data, change the model, change the prediction schema, or automatically retry predictions.

## Apply on macOS

1. Stop the API and Streamlit processes with `Ctrl+C` in their Terminal windows.
2. Make a backup copy of your project folder.
3. Extract this ZIP into the existing `financial-model-health-monitoring-platform` project folder, allowing the two listed source/test files to be replaced or added.
4. Activate the existing virtual environment and run:

```bash
cd ~/Desktop/financial-model-health-monitoring-platform
source .venv/bin/activate
python -m pytest -q
```

5. If tests pass, restart the API:

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8002
```

6. Open `http://127.0.0.1:8002/health`. Under normal conditions, expect:
   - `status`: `healthy`
   - `model_artifact_available`: `true`
   - `database_status`: `healthy`

## Failure behaviour covered

| Simulated condition | Expected result |
|---|---|
| SQLite health check fails | `/health` returns `degraded` and `database_status: unavailable` |
| Model artifact missing | `POST /predict` returns HTTP 503 |
| Audit write fails | `POST /predict` returns a controlled HTTP 500 response |
| Model inference fails | `POST /predict` returns a controlled HTTP 500 response |
| Model artifact restored | A subsequent prediction succeeds |

## Important notes

- These are automated failure-injection tests. They do not intentionally damage your real database or delete your model.
- A prediction whose inference succeeds but whose audit write fails is returned as an error. This preserves the platform's current rule that an assessment is not reported as successful unless it is audited.
- FastAPI startup deprecation and scikit-learn artifact-version warnings are separate maintenance items; they do not indicate a failed test.
- The tests were run in the patch workspace, not on your Mac. Run them locally to verify your environment.
