"""Churn prediction API."""
import json
import os
import time
from pathlib import Path
from typing import Literal

import joblib
import pandas as pd
from fastapi import FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field

MODEL_PATH = os.getenv("MODEL_PATH", "models/model.joblib")
FEATURES = ["tenure_months", "monthly_charges", "contract", "internet_service", "support_calls"]

# Lab 5: the numbers Prometheus scrapes from /metrics
REQUESTS = Counter("http_requests_total", "HTTP requests", ["method", "path", "status"])
LATENCY = Histogram(
    "http_request_duration_seconds", "HTTP request latency in seconds", ["path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0, 2.5),
)
PREDICTIONS = Histogram(
    "churn_prediction_probability", "Predicted churn probability",
    buckets=(0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0),
)
KNOWN_PATHS = {"/health", "/predict"}  # anything else is "other", so labels stay few


class Customer(BaseModel):
    tenure_months: int = Field(ge=0, le=120)
    monthly_charges: float = Field(gt=0)
    contract: Literal["month-to-month", "one-year", "two-year"]
    internet_service: str = Field(min_length=1)
    support_calls: int = Field(ge=0)


app = FastAPI(title="AI381 churn API")
model = joblib.load(MODEL_PATH)
# which model is running: commit, MLflow run ID, data hash (written by scripts/promote.py)
META_PATH = Path(MODEL_PATH).parent / "metadata.json"
meta = json.loads(META_PATH.read_text()) if META_PATH.exists() else {"model_version": "local"}


@app.middleware("http")
async def record_metrics(request: Request, call_next):
    path = request.url.path
    if path == "/metrics":
        return await call_next(request)
    label = path if path in KNOWN_PATHS else "other"
    start = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        LATENCY.labels(label).observe(time.perf_counter() - start)
        REQUESTS.labels(request.method, label, str(status)).inc()


@app.get("/health")
def health():
    return {"status": "ok", **meta}


@app.get("/metrics", include_in_schema=False)
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/predict")
def predict(customer: Customer):
    X = pd.DataFrame([customer.model_dump()])[FEATURES]
    p = float(model.predict_proba(X)[0, 1])
    PREDICTIONS.observe(p)
    return {"churn_probability": round(p, 3), "model_version": meta.get("model_version")}
# lab5 demo
