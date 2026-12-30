import logging
def test_database_initialization_failure_is_logged(monkeypatch, caplog):
    def failed_connection(*args, **kwargs):
        raise RuntimeError("Database unavailable")

    monkeypatch.setattr(
        duckdb_manager.duckdb,
        "connect",
        failed_connection
    )

    with caplog.at_level(logging.ERROR, logger="database.duckdb_manager"):
        with pytest.raises(RuntimeError, match="Database unavailable"):
            DuckDBManager()

    assert "Failed to establish DuckDB connection." in caplog.text


def test_query_execution_failure_is_logged(database_path, caplog):
    db = DuckDBManager()

    with caplog.at_level(logging.ERROR, logger="database.duckdb_manager"):
        with pytest.raises(Exception):
            db.execute_query("INVALID SQL QUERY")

    assert "DuckDB query execution failed." in caplog.text
    db.close()


def test_fetch_failure_is_logged(database_path, caplog):
    db = DuckDBManager()

    with caplog.at_level(logging.ERROR, logger="database.duckdb_manager"):
        with pytest.raises(Exception):
            db.fetch_all("INVALID SQL QUERY")

    assert "DuckDB fetch operation failed." in caplog.text
    db.close()


def test_database_connection_close_is_logged(database_path, caplog):
    db = DuckDBManager()

    with caplog.at_level(logging.INFO, logger="database.duckdb_manager"):
        db.close()

    assert "DuckDB connection closed." in caplog.text
import pytest

import database.duckdb_manager as duckdb_manager
from database.duckdb_manager import DuckDBManager


@pytest.fixture
def database_path(tmp_path, monkeypatch):
    """Use a temporary database for isolated testing."""
    test_db = tmp_path / "test_finopsflow.duckdb"
    monkeypatch.setattr(duckdb_manager, "DB_PATH", test_db)
    return test_db


def test_database_connection_initialization(database_path):
    db = DuckDBManager()

    assert db.connection is not None
    assert db._is_closed is False
    assert database_path.exists()

    db.close()


def test_execute_query(database_path):
    db = DuckDBManager()

    result = db.execute_query("SELECT 10 + 20").fetchone()

    assert result[0] == 30

    db.close()


def test_parameterized_query_execution(database_path):
    db = DuckDBManager()

    result = db.execute_query(
        "SELECT ? + ?",
        [10, 20]
    ).fetchone()

    assert result[0] == 30

    db.close()


def test_fetch_all(database_path):
    db = DuckDBManager()

    results = db.fetch_all(
        "SELECT * FROM (VALUES (1), (2), (3)) AS numbers(value)"
    )

    assert results == [(1,), (2,), (3,)]

    db.close()


def test_fetch_all_with_parameters(database_path):
    db = DuckDBManager()

    results = db.fetch_all(
        "SELECT ? AS value",
        [100]
    )

    assert results == [(100,)]

    db.close()


def test_query_after_close_raises_error(database_path):
    db = DuckDBManager()
    db.close()

    with pytest.raises(
        RuntimeError,
        match="DuckDB connection is already closed"
    ):
        db.execute_query("SELECT 1")


def test_close_is_idempotent(database_path):
    db = DuckDBManager()

    db.close()
    db.close()

    assert db._is_closed is True


def test_context_manager_closes_connection(database_path):
    with DuckDBManager() as db:
        result = db.fetch_all("SELECT 100")

        assert result == [(100,)]
        assert db._is_closed is False

    assert db._is_closed is True


def test_context_manager_closes_after_exception(database_path):
    db = None

    with pytest.raises(ValueError):
        with DuckDBManager() as connection:
            db = connection
            raise ValueError("Test exception")

    assert db._is_closed is True
