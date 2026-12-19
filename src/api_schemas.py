"""Schémas Pydantic de l'API ChurnML."""
from pydantic import BaseModel, ConfigDict,Field


class CustomerInput(BaseModel):
    """Un client à prédire (sans customer_id ni churn)."""
    age: int = Field(..., ge=0)
    tenure_months: int = Field(..., ge=0)
    monthly_charges: float = Field(..., ge=0)
    contract_type: str = Field(..., pattern="^(month-to-month|one-year|two-year)$")
    support_calls: int = Field(..., ge=0)


class PredictRequest(BaseModel):
    customers: list[CustomerInput]


class PredictItem(BaseModel):
    churn_prediction: int
    churn_probability: float


class PredictResponse(BaseModel):
    predictions: list[PredictItem]


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    customer_id: str
    age: int
    tenure_months: int
    monthly_charges: float
    contract_type: str
    support_calls: int
    churn: int



class StatsOut(BaseModel):
    total_customers: int
    churn_rate: float
    avg_monthly_charges: float
    by_contract: dict[str, int]