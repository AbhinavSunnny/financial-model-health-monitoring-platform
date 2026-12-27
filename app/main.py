import logging
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

from app.database import (
    get_connection, get_prediction_count, get_recent_predictions,
    initialize_database, save_prediction, search_predictions
)
from app.schemas import PredictionRequest, PredictionResponse
from monitoring.drift import assess_data_quality, assess_drift, FEATURE_COLUMNS

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = PROJECT_ROOT / "ml" / "models" / "uci_credit_default_random_forest.joblib"
MODEL_NAME = "UCI_RandomForestClassifier"

app = FastAPI(
    title="Financial Model Health Monitoring Platform",
    description="Monitoring API using the UCI historical credit-card default research dataset."
)
HTTP_REQUESTS = Counter("http_requests_total", "Total HTTP requests", ["method"])
HTTP_REQUEST_DURATION = Histogram("http_request_duration_seconds", "HTTP request duration", ["method"])
HTTP_ERRORS = Counter("http_errors_total", "HTTP errors", ["method", "status_code"])
PREDICTIONS_TOTAL = Counter("financial_predictions_total", "Total predictions", ["prediction"])
SERVICE_HEALTH = Gauge(
    "financial_model_service_health",
    "1 when the model artifact and database health checks both pass, otherwise 0",
)
MODEL_ARTIFACT_HEALTH = Gauge(
    "financial_model_model_artifact_available",
    "1 when the expected trained model artifact exists, otherwise 0",
)
DATABASE_HEALTH = Gauge(
    "financial_model_database_health",
    "1 when the prediction audit database is reachable, otherwise 0",
)
_model = None


def get_model():
    global _model
    if _model is None:
        if not MODEL_PATH.exists():
            raise RuntimeError(f"Trained model file not found: {MODEL_PATH}")
        _model = joblib.load(MODEL_PATH)
    return _model


@app.on_event("startup")
async def startup_event():
    initialize_database()


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("Unexpected API error request_id=%s", request_id)
        response = JSONResponse(status_code=500, content={"detail": "Internal server error"})
    elapsed = time.perf_counter() - started
    response.headers["X-Request-ID"] = request_id
    if request.url.path != "/metrics":
        HTTP_REQUESTS.labels(method=request.method).inc()
        HTTP_REQUEST_DURATION.labels(method=request.method).observe(elapsed)
        if response.status_code >= 400:
            HTTP_ERRORS.labels(method=request.method, status_code=str(response.status_code)).inc()
    return response


@app.get("/health")
async def health_check():
    model_available = MODEL_PATH.exists()
    database_available = False
    try:
        with get_connection() as connection:
            connection.execute("SELECT 1").fetchone()
        database_available = True
    except Exception:
        logger.exception("Database health check failed")

    healthy = model_available and database_available
    MODEL_ARTIFACT_HEALTH.set(1 if model_available else 0)
    DATABASE_HEALTH.set(1 if database_available else 0)
    SERVICE_HEALTH.set(1 if healthy else 0)
    return {
        "status": "healthy" if healthy else "degraded",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": "Financial Model Health Monitoring Platform",
        "model_artifact_available": model_available,
        "model_name": MODEL_NAME,
        "dataset": "UCI Default of Credit Card Clients (historical research data)",
        "database": "configured" if database_available else "unavailable",
        "database_status": "healthy" if database_available else "unavailable",
    }


@app.post("/predict", response_model=PredictionResponse)
async def predict(payload: PredictionRequest, request: Request):
    try:
        model = get_model()
    except Exception:
        logger.exception("Model loading failed")
        raise HTTPException(status_code=503, detail="Trained UCI model is unavailable.")
    inputs = payload.model_dump()
    features = pd.DataFrame([[inputs[c] for c in FEATURE_COLUMNS]], columns=FEATURE_COLUMNS)
    try:
        prediction = int(model.predict(features)[0])
        probabilities = model.predict_proba(features)[0]
        probability_by_class = {str(int(label)): float(prob)
                                for label, prob in zip(model.classes_, probabilities)}
        probability = probability_by_class.get("1", 0.0)
        request_id = request.state.request_id
        save_prediction(request_id, inputs, prediction, probability)
        PREDICTIONS_TOTAL.labels(prediction=str(prediction)).inc()
        return PredictionResponse(
            request_id=request_id,
            prediction=prediction,
            prediction_label="default_risk" if prediction == 1 else "no_default_risk",
            default_probability=round(probability, 6),
            model_name=MODEL_NAME,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
    except Exception:
        logger.exception("Prediction failed request_id=%s", request.state.request_id)
        raise HTTPException(status_code=500, detail="Prediction could not be completed.")


@app.get("/predictions")
async def prediction_history(
    limit: int = Query(default=100, ge=1, le=5000),
    request_id: str | None = Query(default=None, min_length=3, max_length=64),
):
    """List recent prediction audit records for the user interface and reports."""
    records = search_predictions(limit=limit, request_id=request_id)
    return {"count": len(records), "records": records}


@app.get("/monitoring/summary")
async def monitoring_summary(limit: int = Query(default=500, ge=1, le=5000)):
    records = get_recent_predictions(limit)
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "total_predictions_in_database": get_prediction_count(),
        "records_analyzed": len(records),
        "data_quality": assess_data_quality(records),
        "drift": assess_drift(records),
    }


@app.get("/monitoring/data-quality")
async def monitoring_data_quality(limit: int = Query(default=500, ge=1, le=5000)):
    return assess_data_quality(get_recent_predictions(limit))


@app.get("/monitoring/drift")
async def monitoring_drift(limit: int = Query(default=500, ge=1, le=5000)):
    try:
        return assess_drift(get_recent_predictions(limit))
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.get("/metrics", include_in_schema=False)
async def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
