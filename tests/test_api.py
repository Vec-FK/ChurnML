"""Tests de l'API ChurnML (issue #31)."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.data_loading import load_data
from src.feature_engineering import transform
from src.model_persistence import save_model
from src.model_training import train

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample" / "churn_sample.csv"
NON_FEATURES = ["customer_id", "contract_type", "churn"]


@pytest.fixture
def trained_model():
    """Entraîne un petit modèle sur l'échantillon."""
    df = load_data(SAMPLE)
    X = transform(df).drop(columns=NON_FEATURES)
    return train(X, df["churn"])


@pytest.fixture
def client(tmp_path, trained_model):
    """Client de test avec modèle chargé."""
    model_path = tmp_path / "model.joblib"
    save_model(trained_model, model_path)
    app.state.model = trained_model
    with TestClient(app) as c:
        yield c
    app.state.model = None


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_version(client):
    r = client.get("/version")
    assert r.status_code == 200
    assert "version" in r.json()


def test_predict_invalid_payload(client):
    r = client.post("/predict", json={})
    assert r.status_code == 422


def test_predict_valid_payload(client):
    payload = {
        "customers": [
            {
                "age": 34,
                "tenure_months": 12,
                "monthly_charges": 65.5,
                "contract_type": "month-to-month",
                "support_calls": 3,
            }
        ]
    }
    r = client.post("/predict", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert len(body["predictions"]) == 1
    assert 0 <= body["predictions"][0]["churn_probability"] <= 1
    assert body["predictions"][0]["churn_prediction"] in (0, 1)


def test_predict_bad_contract_type(client):
    payload = {
        "customers": [
            {
                "age": 34,
                "tenure_months": 12,
                "monthly_charges": 65.5,
                "contract_type": "weekly",
                "support_calls": 3,
            }
        ]
    }
    r = client.post("/predict", json=payload)
    assert r.status_code == 422