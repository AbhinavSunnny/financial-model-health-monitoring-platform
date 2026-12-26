# Phase 9 – Drift Monitoring Reliability Patch

## What changed

- Drift PSI is no longer calculated until there are at least **100** recent assessment records.
- It also requires at least **30 distinct input profiles**. Repeated identical or near-identical form submissions do not count as independent profiles.
- When either gate is not met, the API returns `insufficient_data`, the sample counts, thresholds, and an explanation. It does not label the sample as stable or drifted.
- Once both gates are met, the existing PSI threshold (0.20) and 19-feature baseline comparison remain in place.
- The Operations page now explains the sample and representativeness requirements.
- Added tests for repeated profiles, small samples, and the eligible-sample path.
- Added `pytest.ini` so pytest runs only the active `tests/` directory and uses the project root for imports; this avoids collecting old backup tests.

## Apply on macOS

1. Stop the API and Streamlit processes with `Ctrl+C` in their Terminal windows.
2. Make a copy of your project folder as a backup.
3. Extract this patch ZIP into the existing `financial-model-health-monitoring-platform` folder, allowing the listed files to be replaced.
4. Activate the project's virtual environment and run:

```bash
source .venv/bin/activate
python -m pytest -q
```

5. Start the API:

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8002
```

6. In another Terminal tab, start the dashboard:

```bash
streamlit run dashboard/app.py --server.port 8503
```

7. Refresh the Operations page. With the current 37 records, the drift panel should show **Insufficient Data**, not a PSI drift alert. This is expected and safer than interpreting the current demo sample as representative.

## Important interpretation

The 100-record and 30-distinct-profile gates are conservative MVP safeguards, not proof of statistical representativeness. For a real monitoring deployment, use a time-bounded, representative traffic window; segment by source/cohort where appropriate; monitor missingness and schema changes; and validate PSI binning and thresholds against known stable and shifted datasets.

This patch does not add automatic retries to `POST /predict`: blindly retrying a prediction request could create duplicate audit records. Safe retry/idempotency handling should be implemented together with an idempotency key and database uniqueness constraint in a later reliability step.

## Verification performed in the patch workspace

- `python -m pytest -q`: **31 passed**.
- Four warnings remain: FastAPI `on_event` deprecation (2 warnings) and scikit-learn artifact version mismatch (2 warnings; model artifact saved with 1.9.1, audit environment has 1.8.0).
- No changes were made to the trained model, input schema, prediction endpoint, history, or report generation.
