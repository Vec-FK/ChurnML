"""API FastAPI de prédiction du churn (issue #31).

Routes : /health, /ready, /version, /predict, /customers/{id}, /stats.
"""
import os
from contextlib import asynccontextmanager

import socket

import pandas as pd
from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from api.db import get_db
from api.models import Customer
from api.schemas import (
    CustomerOut,
    PredictItem,
    PredictRequest,
    PredictResponse,
    StatsOut,
)
from src.feature_engineering import transform
from src.model_persistence import load_model

MODEL_PATH = os.getenv("MODEL_PATH", "models/model.joblib")
API_VERSION = os.getenv("VERSION", "2.0.0-rc.1")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Charge le modèle au démarrage ; le libère à l'arrêt."""
    try:
        app.state.model = load_model(MODEL_PATH)
    except FileNotFoundError:
        app.state.model = None  # /ready répondra 503
    yield
    app.state.model = None


app = FastAPI(title="ChurnML API", version=API_VERSION, lifespan=lifespan)


@app.get("/health")
def health():
    """Liveness : le processus répond."""
    return {"status": "ok"}


@app.get("/ready")
def ready(db: Session = Depends(get_db)):
    """Readiness : modèle chargé + base accessible."""
    if app.state.model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {"status": "ready"}


@app.get("/version")
def version():
    """Version de l'API et nom du pod (scénario A : répartition de charge)."""
    return {
        "version": os.getenv("APP_VERSION", "dev"),
        "pod": socket.gethostname(),
    }


@app.post("/predict", response_model=PredictResponse)
def predict(payload: PredictRequest):
    """Prédit le churn pour une liste de clients."""
    if app.state.model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")

    df = pd.DataFrame([c.model_dump() for c in payload.customers])
    features = transform(df)
    X = features[list(app.state.model.feature_names_in_)]

    preds = app.state.model.predict(X)
    probs = app.state.model.predict_proba(X)[:, 1].round(3)

    return PredictResponse(
        predictions=[
            PredictItem(churn_prediction=int(p), churn_probability=float(pr))
            for p, pr in zip(preds, probs)
        ]
    )


@app.get("/customers/{customer_id}", response_model=CustomerOut)
def get_customer(customer_id: str, db: Session = Depends(get_db)):
    """Route métier : infos d'un client depuis PostgreSQL."""
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer


@app.get("/stats", response_model=StatsOut)
def stats(db: Session = Depends(get_db)):
    """Route métier : statistiques agrégées depuis PostgreSQL."""
    total = db.execute(text("SELECT count(*) FROM customers")).scalar()
    churn_rate = db.execute(
        text("SELECT avg(churn)::float FROM customers")
    ).scalar()
    avg_charges = db.execute(
        text("SELECT avg(monthly_charges)::float FROM customers")
    ).scalar()
    by_contract = dict(
        db.execute(
            text("SELECT contract_type, count(*) FROM customers GROUP BY contract_type")
        ).all()
    )
    return StatsOut(
        total_customers=total or 0,
        churn_rate=float(churn_rate or 0),
        avg_monthly_charges=float(avg_charges or 0),
        by_contract=by_contract,
    )