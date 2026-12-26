# Phase 11 — Load Testing & Performance Benchmarking

## Goal

Measure how the existing local API behaves under a small, controlled number of
concurrent clients. This phase records response time, request throughput, and
failures. It does not change API application code.

## Safety and scope

- Start with the read-only `ReadOnlyMonitoringUser` workload.
- On this MacBook Air M1 (16 GB RAM), begin with 1 user, then 3, then 5.
- Do not jump directly to high concurrency or run a long stress test.
- Do not run a load test against a public or production service.
- The optional `PredictionInferenceUser` sends `POST /predict`. Each successful
  prediction is permanently added to the SQLite prediction audit history.
  Use it only after backing up the DB or configuring a separate test DB.
- The model uses a historical research dataset and is not validated for actual
  lending decisions. Load-test predictions are technical test traffic only.

## 1. Install Locust

From the project root, with the project's virtual environment activated:

```bash
cd ~/Desktop/financial-model-health-monitoring-platform
source .venv/bin/activate
python -m pip install -r requirements-loadtest.txt
```

Confirm installation:

```bash
locust --version
```

## 2. Start the API

Keep the API running in Terminal 1:

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8002
```

If port 8002 is already occupied, do not start a second API instance. Check it:

```bash
curl -i http://127.0.0.1:8002/health
```

Continue only when the response is `HTTP/1.1 200 OK` and its JSON has
`"status":"healthy"`.

## 3. Prepare the reports folder

In Terminal 2:

```bash
cd ~/Desktop/financial-model-health-monitoring-platform
source .venv/bin/activate
mkdir -p reports
```

## 4. Run a small read-only baseline

One virtual user for 60 seconds:

```bash
locust -f load_tests/locustfile.py \
  --headless \
  --host http://127.0.0.1:8002 \
  --user-classes ReadOnlyMonitoringUser \
  --users 1 \
  --spawn-rate 1 \
  --run-time 60s \
  --csv reports/phase11_1user \
  --html reports/phase11_1user.html
```

Then repeat with 3 users:

```bash
locust -f load_tests/locustfile.py \
  --headless \
  --host http://127.0.0.1:8002 \
  --user-classes ReadOnlyMonitoringUser \
  --users 3 \
  --spawn-rate 1 \
  --run-time 60s \
  --csv reports/phase11_3users \
  --html reports/phase11_3users.html
```

Only continue to 5 users if the API remains responsive and the Mac is not
under heavy CPU or memory pressure:

```bash
locust -f load_tests/locustfile.py \
  --headless \
  --host http://127.0.0.1:8002 \
  --user-classes ReadOnlyMonitoringUser \
  --users 5 \
  --spawn-rate 1 \
  --run-time 60s \
  --csv reports/phase11_5users \
  --html reports/phase11_5users.html
```

## 5. What to record

For each run, capture:

- Total requests and requests per second (RPS)
- Median response time (P50)
- 95th percentile response time (P95)
- 99th percentile response time (P99)
- Failure count and failure percentage
- Mac CPU and memory pressure during the run

Use Locust's terminal summary and generated HTML report. CSV files are also
saved in `reports/`. Do not claim a performance target has been met until the
results are reviewed.

## 6. Optional inference benchmark — only with a separate or backed-up DB

The default read-only scenario does not change the prediction history. The
inference scenario does write audit rows. To avoid mixing load-test traffic
with your existing 37 assessment records, first make a backup and use a
separate database path for the API process.

Example backup (run from the project root):

```bash
cp data/predictions_uci.db data/predictions_uci.before_phase11.db
```

Start a separate test API process after stopping the current API process:

```bash
FINANCIAL_MODEL_DB_PATH="$PWD/data/phase11_loadtest.db" \
uvicorn app.main:app --host 127.0.0.1 --port 8002
```

Then in another terminal run a brief, low-load inference test:

```bash
locust -f load_tests/locustfile.py \
  --headless \
  --host http://127.0.0.1:8002 \
  --user-classes PredictionInferenceUser \
  --users 1 \
  --spawn-rate 1 \
  --run-time 30s \
  --csv reports/phase11_inference_1user \
  --html reports/phase11_inference_1user.html
```

The separate DB path applies only to the process started with that environment
variable. Confirm the API starts correctly before running this optional test.
Restore your usual API start command afterward. Do not delete the original
database or backup.

## 7. Completion criteria

Phase 11 can be marked complete after:

1. The read-only 1-, 3-, and 5-user runs finish.
2. The API remains healthy after each run.
3. Locust reports are saved.
4. Request failures and P50/P95/P99 latency are reviewed.
5. Any bottlenecks are documented rather than hidden.

No universal latency threshold is assumed for this local development machine.
Compare the 1-, 3-, and 5-user results and explain how latency and failures
change as concurrency increases.
