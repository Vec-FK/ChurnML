"""Modèle ORM de la table customers (créée par pg-load, issue #29)."""
from sqlalchemy import Column, Integer, Numeric, SmallInteger, String

from src.api_db import Base


class Customer(Base):
    __tablename__ = "customers"

    customer_id = Column(String(20), primary_key=True)
    age = Column(Integer, nullable=False)
    tenure_months = Column(Integer, nullable=False)
    monthly_charges = Column(Numeric(10, 2), nullable=False)
    contract_type = Column(String(32), nullable=False)
    support_calls = Column(Integer, nullable=False)
    churn = Column(SmallInteger, nullable=False)