"""Connexion PostgreSQL pour l'API (SQLAlchemy) — engine paresseux."""
import os
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker


def get_database_url() -> str:
    """Construit l'URL PostgreSQL depuis POSTGRES_* (ou DATABASE_URL).

    Aucun mot de passe par défaut : POSTGRES_PASSWORD est obligatoire.
    """
    url = os.getenv("DATABASE_URL")
    if url:
        return url.replace("postgresql://", "postgresql+psycopg2://", 1)

    password = os.getenv("POSTGRES_PASSWORD")
    if not password:
        raise RuntimeError(
            "POSTGRES_PASSWORD (ou DATABASE_URL) est requis pour l'API."
        )

    user = os.getenv("POSTGRES_USER", "churnml")
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    database = os.getenv("POSTGRES_DB", "churnml")
    return f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{database}"


@lru_cache(maxsize=1)
def get_engine():
    """Engine SQLAlchemy créé à la première utilisation (fail-fast ici)."""
    return create_engine(get_database_url(), pool_pre_ping=True)


@lru_cache(maxsize=1)
def get_sessionmaker():
    """Sessionmaker lié à l'engine paresseux."""
    return sessionmaker(
        bind=get_engine(), autoflush=False, autocommit=False
    )


Base = declarative_base()


def get_db():
    """Dépendance FastAPI : fournit une session puis la ferme."""
    SessionLocal = get_sessionmaker()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()