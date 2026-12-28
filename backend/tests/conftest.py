"""The tests run against a real PostgreSQL, in a database of their own that is created again for every run."""
import asyncio
import os
import sys
import tempfile
from itertools import count
from pathlib import Path

import psycopg
import pytest

TEST_DB = "giveandtake_test"

# Before the first import of the app: it reads its settings at import time.
# load_dotenv() does not overwrite these, so a .env file with other values does no harm.
os.environ["DB_HOST"] = os.getenv("TEST_DB_HOST", "localhost")
os.environ["DB_PORT"] = os.getenv("TEST_DB_PORT", "5432")
os.environ["DB_USER"] = os.getenv("TEST_DB_USER", "giveandtake")
os.environ["DB_PASSWORD"] = os.getenv("TEST_DB_PASSWORD", "giveandtake")
os.environ["DB_NAME"] = TEST_DB
os.environ["EMAIL_ENABLED"] = "false"
os.environ["STORAGE_TYPE"] = "local"
_media = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ["MEDIA_DIR"] = _media.name

if sys.platform == "win32":
    # psycopg cannot use the default event loop of Windows
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from fastapi.testclient import TestClient  # noqa: E402

from core import rate_limit  # noqa: E402
from main import app  # noqa: E402
from scripts.bootstrap_db import db_dsn, load_cities_fixture, run_sql_migrations  # noqa: E402

BACKEND = Path(__file__).resolve().parents[1]
PASSWORD = "a-password"


@pytest.fixture(scope="session")
def database():
    with psycopg.connect(db_dsn().replace(TEST_DB, "postgres"), autocommit=True) as admin:
        admin.execute(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)")
        admin.execute(f"CREATE DATABASE {TEST_DB}")
    with psycopg.connect(db_dsn()) as conn:
        run_sql_migrations(conn, BACKEND / "migrations")
        load_cities_fixture(conn, BACKEND / "cities.json")


@pytest.fixture
def db(database):
    with psycopg.connect(db_dsn(), autocommit=True) as conn:
        yield conn


@pytest.fixture(scope="session")
def client(database):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def _no_limit_left_over():
    rate_limit.reset()


_numbers = count(1)


class Account:
    def __init__(self, client, db, **rights):
        self.username = f"user{next(_numbers)}"
        response = client.post("/api/users/", json={"username": self.username, "password": PASSWORD})
        assert response.status_code == 201, response.text
        self.id = response.json()["id"]
        for column, value in rights.items():
            db.execute(f"UPDATE auth_user SET {column} = %s WHERE id = %s", (value, self.id))
        response = client.post("/api/auth/", json={"username": self.username, "password": PASSWORD})
        assert response.status_code == 200, response.text
        self.token = response.json()["token"]
        self.headers = {"Authorization": f"Token {self.token}"}
        rate_limit.reset()


@pytest.fixture
def account(client, db):
    return lambda **rights: Account(client, db, **rights)
