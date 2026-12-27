import duckdb
from pathlib import Path


# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Database file location
DB_PATH = BASE_DIR / "data" / "finopsflow.duckdb"


class DuckDBManager:
    """Manage DuckDB database connections safely."""

    def __init__(self):
        """Initialize DuckDB database connection."""

        self.connection = duckdb.connect(str(DB_PATH))
        self._is_closed = False

        print("FinOpsFlow DuckDB connection established.")

    def _ensure_open(self):
        """Check whether the database connection is available."""

        if self._is_closed:
            raise RuntimeError("DuckDB connection is already closed.")

    def execute_query(self, query, parameters=None):
        """Execute SQL queries with optional parameters."""

        self._ensure_open()

        if parameters is not None:
            return self.connection.execute(query, parameters)

        return self.connection.execute(query)

    def fetch_all(self, query, parameters=None):
        """Fetch all records from a query."""

        self._ensure_open()

        if parameters is not None:
            return self.connection.execute(query, parameters).fetchall()

        return self.connection.execute(query).fetchall()

    def close(self):
        """Close database connection safely."""

        if not self._is_closed:
            self.connection.close()
            self._is_closed = True
            print("DuckDB connection closed.")

    def __enter__(self):
        """Support context manager usage."""

        self._ensure_open()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        """Automatically close connection after usage."""

        self.close()
        return False