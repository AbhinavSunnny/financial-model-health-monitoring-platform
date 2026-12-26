# Phase 12 — Automated CI and Performance Smoke Testing

## What this phase adds

- A GitHub Actions workflow that runs on pushes, pull requests, and manual dispatch.
- The existing pytest suite runs first.
- CI starts the FastAPI service and verifies that the API, model artifact, and disposable SQLite database are healthy.
- Locust runs the existing `ReadOnlyMonitoringUser` workload with 2 virtual users for 20 seconds.
- The result checker fails the workflow if any requests fail, no requests are recorded, or aggregate P95 latency exceeds 1,000 ms.
- Locust CSV/HTML reports and the API log are uploaded as a GitHub Actions artifact for 14 days.

## Safety and interpretation

- CI sets `FINANCIAL_MODEL_DB_PATH` to a temporary database under the GitHub runner's temp directory. It does not use or modify a developer's local prediction history database.
- The selected Locust class only sends GET requests. Do not change this workflow to use `PredictionInferenceUser` unless you intentionally want test predictions written to the CI database.
- The 1,000 ms P95 value is a generous CI smoke-test guardrail to catch severe slowdowns. It is not a production SLA, a target for lending applications, or a direct comparison against the MacBook Air measurements from Phase 11. GitHub-hosted runners have different and variable performance characteristics.
- The workflow runs a smoke test, not a full multi-user capacity test. Keep the longer 1/3/5/10/15/20-user benchmarks as a controlled local exercise.
- The model and baseline files must be present in the GitHub repository at:
  - `ml/models/uci_credit_default_random_forest.joblib`
  - `data/uci_credit_card_baseline.csv`

## Apply on macOS

1. Back up the existing project folder.
2. Extract this patch ZIP into the project root, preserving the `.github/workflows/` and `scripts/` folder paths. It adds the workflow, checker, `.gitignore`, and this guide; it does not replace application code, model files, or database files.
3. From the project root, activate your existing environment and run a local syntax check:

   ```bash
   cd ~/Desktop/financial-model-health-monitoring-platform
   source .venv/bin/activate
   python -m py_compile scripts/check_locust_results.py
   ```

4. Commit and push the new files to the GitHub repository that contains this project. GitHub Actions will start automatically after the push. A GitHub repository and push access are required; this patch does not create or configure a repository.
5. Open the repository's **Actions** tab and select **CI - Tests and Performance Smoke**. Open the latest run to see the pytest/Locust results and download `phase12-ci-performance-reports` under **Artifacts**.

## Local checker usage

After a Locust run that generated `reports/phase12_ci_stats.csv`:

```bash
python scripts/check_locust_results.py \
  --csv-prefix reports/phase12_ci \
  --max-p95-ms 1000
```

The workflow uses the same checker automatically.

## Troubleshooting

- If the readiness step fails, inspect the uploaded `api.log` artifact. Also confirm the model and baseline paths above exist in the repository.
- If pytest fails, fix the test failure before treating the performance result as meaningful.
- If the smoke test fails, inspect the Locust HTML/CSV reports and API log. Do not raise the P95 guardrail simply to make a failing run pass; first determine whether the delay is environmental or caused by the application.
- The `.gitignore` added in this patch excludes local virtual environments, caches, reports, SQLite databases, and logs from future untracked additions. It does not automatically untrack files that were already committed to Git.

## Completion criteria

Phase 12 is complete after a GitHub Actions run shows:

1. Dependency installation succeeds.
2. The full pytest suite passes.
3. API readiness confirms model and database health.
4. Locust reports zero failed requests and the P95 guardrail passes.
5. The report artifact is available for inspection.

A successful CI smoke test demonstrates repeatable automated checks. It does not by itself establish production capacity, real-world model validity, or a service-level guarantee.
