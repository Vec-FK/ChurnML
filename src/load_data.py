"""
    - lit la connexion depuis DATABASE_URL ou POSTGRES_* (aucun secret en dur) ;
    - crée la table customers depuis db/schema.sql si besoin ;
    - charge data/sample/churn_sample.csv de façon idempotente
    (ON CONFLICT (customer_id) DO NOTHING).
"""

from __future__ import annotations

import csv
import os
from pathlib import Path

import psycopg2

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "db" / "schema.sql"
DEFAULT_CSV = ROOT / "data" / "sample" / "churn_sample.csv"

REQUIRED_COLUMNS = [
    "customer_id",
    "age",
    "tenure_months",
    "monthly_charges",
    "contract_type",
    "support_calls",
    "churn",
]

INSERT_SQL = """
INSERT INTO customers (
    customer_id, age, tenure_months, monthly_charges,
    contract_type, support_calls, churn
) VALUES (%s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (customer_id) DO NOTHING
"""


def get_database_url() -> str:
    """Retourne l'URL PostgreSQL depuis l'environnement, jamais en dur."""
    url = os.getenv("DATABASE_URL")
    if url:
        # .env.example utilise le driver "postgresql+psycopg2".
        return url.replace("postgresql+psycopg2://", "postgresql://", 1)

    password = os.getenv("POSTGRES_PASSWORD")
    if not password:
        raise SystemExit(
            "Définissez DATABASE_URL ou POSTGRES_PASSWORD (voir .env.example)."
        )
    user = os.getenv("POSTGRES_USER", "churnml")
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    database = os.getenv("POSTGRES_DB", "churnml")
    return f"postgresql://{user}:{password}@{host}:{port}/{database}"


def read_rows(csv_path: Path) -> list[tuple]:
    """Lit le CSV et renvoie des tuples déjà typés pour PostgreSQL."""
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV introuvable : {path}")

    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        reader.fieldnames = [
            str(name).strip().lower() for name in (reader.fieldnames or [])
        ]
        missing = [c for c in REQUIRED_COLUMNS if c not in reader.fieldnames]
        if missing:
            raise ValueError(f"Colonnes manquantes dans le CSV : {missing}")

        rows = []
        for line_no, row in enumerate(reader, start=2):
            try:
                rows.append(
                    (
                        row["customer_id"].strip(),
                        int(row["age"]),
                        int(row["tenure_months"]),
                        float(row["monthly_charges"]),
                        row["contract_type"].strip(),
                        int(row["support_calls"]),
                        int(row["churn"]),
                    )
                )
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Ligne {line_no} invalide dans {path} : {exc}") from exc
    return rows


def create_schema(cursor) -> None:
    """Exécute db/schema.sql (IF NOT EXISTS = sans danger à relancer)."""
    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    for statement in sql.split(";"):
        if statement.strip():
            cursor.execute(statement)


def load_data(connection, csv_path: Path | None = None) -> int:
    """Crée le schéma puis charge le CSV. Retourne le nombre de lignes insérées."""
    path = Path(csv_path) if csv_path else DEFAULT_CSV
    rows = read_rows(path)
    with connection.cursor() as cursor:
        create_schema(cursor)
        cursor.executemany(INSERT_SQL, rows)
    return cursor.rowcount


def verify(connection) -> tuple[int, list[tuple]]:
    """Vérification demandée par l'issue : count(*) + échantillon."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT count(*) FROM customers;")
        count = cursor.fetchone()[0]
        cursor.execute(
            "SELECT customer_id, contract_type, churn "
            "FROM customers ORDER BY customer_id LIMIT 3;"
        )
        sample = cursor.fetchall()
    return count, sample


def main() -> None:
    dsn = get_database_url()
    csv_path = Path(os.getenv("CHURN_CSV", DEFAULT_CSV))

    try:
        connection = psycopg2.connect(dsn)
    except psycopg2.OperationalError as exc:
        raise SystemExit(
            f"Connexion PostgreSQL impossible : {exc}\n"
            "Vérifiez DATABASE_URL / POSTGRES_* (voir .env.example)."
        ) from exc

    try:
        with connection:
            inserted = load_data(connection, csv_path)
            count, sample = verify(connection)
    finally:
        connection.close()

    print(f"Lignes insérées cette fois : {inserted}")
    print(f"SELECT count(*) FROM customers; -> {count}")
    print("Échantillon :")
    for row in sample:
        print("  ", row)


if __name__ == "__main__":
    main()