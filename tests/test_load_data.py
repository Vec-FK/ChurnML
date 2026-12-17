"""
 On remplace la vraie connexion par une "route en carton" : une fausse base en mémoire qui respecte ON CONFLICT DO NOTHING.
 
"""

import os
from unittest.mock import patch

from src import load_data as loader


class FakeCursor:
    """Curseur factice : il enregistre les SQL et simule la base."""

    def __init__(self, store):
        self.store = store
        self.executed = []
        self.rowcount = 0
        self._result = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, sql, params=None):
        self.executed.append((sql, params))
        if "SELECT count(*)" in sql:
            self._result = [(len(self.store),)]
        elif "ORDER BY customer_id LIMIT" in sql:
            self._result = [
                (cid, self.store[cid][4], self.store[cid][6])
                for cid in sorted(self.store)[:3]
            ]

    def executemany(self, sql, rows):
        self.executed.append((sql, None))
        inserted = 0
        for row in rows:
            if row[0] in self.store:
                continue  # ON CONFLICT (customer_id) DO NOTHING
            self.store[row[0]] = row
            inserted += 1
        self.rowcount = inserted

    def fetchone(self):
        return self._result[0]

    def fetchall(self):
        return self._result


class FakeConnection:
    """Connexion factice qui garde les lignes en mémoire."""

    def __init__(self):
        self.store = {}
        self.cursors = []

    def cursor(self):
        cursor = FakeCursor(self.store)
        self.cursors.append(cursor)
        return cursor


def test_get_database_url_from_env():
    url = "postgresql+psycopg2://u:p@localhost:5432/db"
    with patch.dict(os.environ, {"DATABASE_URL": url}, clear=True):
        assert loader.get_database_url() == "postgresql://u:p@localhost:5432/db"


def test_get_database_url_from_postgres_vars():
    env = {
        "POSTGRES_USER": "churnml",
        "POSTGRES_PASSWORD": "change-me",
        "POSTGRES_HOST": "db",
        "POSTGRES_PORT": "5432",
        "POSTGRES_DB": "churnml",
    }
    with patch.dict(os.environ, env, clear=True):
        assert loader.get_database_url() == "postgresql://churnml:change-me@db:5432/churnml"


def test_read_rows_sample():
    rows = loader.read_rows(loader.DEFAULT_CSV)
    assert len(rows) == 12
    assert rows[0][0] == "C001"
    assert rows[0][1] == 34
    assert rows[0][3] == 65.5
    assert rows[0][6] == 1


def test_load_data_is_idempotent():
    conn = FakeConnection()
    first = loader.load_data(conn)
    second = loader.load_data(conn)

    assert first == 12
    assert second == 0
    assert len(conn.store) == 12

    sqls = [sql for sql, _ in conn.cursors[0].executed]
    assert any("CREATE TABLE IF NOT EXISTS customers" in sql for sql in sqls)
    assert any("ON CONFLICT (customer_id) DO NOTHING" in sql for sql in sqls)


def test_verify_count_and_sample():
    conn = FakeConnection()
    loader.load_data(conn)
    count, sample = loader.verify(conn)

    assert count == 12
    assert len(sample) == 3
    assert sample[0][0] == "C001"