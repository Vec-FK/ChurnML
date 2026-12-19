"""Connexion PostgreSQL pour l'API (SQLAlchemy)."""
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://churnml:change-me@localhost:5432/churnml",
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


def get_db():
    """Dépendance FastAPI : fournit une session puis la ferme."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()