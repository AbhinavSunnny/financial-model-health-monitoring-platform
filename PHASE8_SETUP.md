# Phase 8 — User assessment workspace

## What this patch adds
- FinTech-style Streamlit workspace with three sections: New assessment, History & reports, and Operations.
- Form for all 19 features expected by the UCI credit-default model.
- Prediction results with probability, model reference, and a clear demonstration-only warning.
- API endpoint `GET /predictions` for recent history and request-reference filtering.
- CSV export with saved inputs and prediction metadata; PDF summary report.
- One test for history retrieval and one for invalid history limits.
- A correction to the existing synthetic training test's `customer_id` dtype expectation.

## Apply the patch safely
1. Make a backup of your current project folder.
2. Extract this ZIP into the existing `financial-model-health-monitoring-platform` folder and allow the listed files to be replaced.
3. Do not delete your existing `data/`, `ml/models/`, or SQLite database files.
4. Activate the project's virtual environment and install requirements:

   ```bash
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

   The model artifact in the supplied project was serialized with scikit-learn 1.9.1, so the requirements file pins that version to avoid cross-version loading warnings.

## Run the application
Open two Terminal tabs, both from the project folder.

**Terminal 1 — API**

```bash
source .venv/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8002
```

**Terminal 2 — UI**

```bash
source .venv/bin/activate
streamlit run dashboard/app.py --server.port 8503
```

Open `http://localhost:8503`. The UI connects to `http://127.0.0.1:8002` by default. The API docs remain at `http://127.0.0.1:8002/docs`.

## Test

```bash
source .venv/bin/activate
PYTHONPATH=. pytest -q tests --ignore=backups
```

## Important model limitation
This is a demonstration interface for the public historical UCI Default of Credit Card Clients dataset. It is not a validated credit underwriting system and must not be used to approve/decline real applicants or make consequential financial decisions. Do not enter personal identifiers or real customer data.

## Audit notes / not included in Phase 8
- The ZIP contains `.venv`, caches, and historical backup folders. This patch intentionally excludes them; do not copy those folders over your working environment.
- The original API uses FastAPI `@app.on_event("startup")`, which emits a deprecation warning. It remains unchanged in this phase to limit changes to the working API lifecycle.
- Monitoring drift results from repeated manual/demo entries can be misleading; PSI is a monitoring signal, not proof of model degradation.
- The broader MLOps reliability scope (circuit breaker/fallback, retries, Docker/Kubernetes, CI/CD, load/failure testing, alerting, and recovery runbooks) remains future work.
