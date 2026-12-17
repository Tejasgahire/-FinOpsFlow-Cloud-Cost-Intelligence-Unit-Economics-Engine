import duckdb
from pathlib import Path


# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Database file location
DB_PATH = BASE_DIR / "data" / "finopsflow.duckdb"


class DuckDBManager:

    def __init__(self):
        """Initialize DuckDB database connection."""

        self.connection = duckdb.connect(str(DB_PATH))

        print("FinOpsFlow DuckDB connection established.")

    def execute_query(self, query, parameters=None):
        """Execute SQL queries."""

        if parameters:
            return self.connection.execute(query, parameters)

        return self.connection.execute(query)

    def fetch_all(self, query):
        """Fetch all records from a query."""

        return self.connection.execute(query).fetchall()

    def close(self):
        """Close database connection."""

        if self.connection:
            self.connection.close()
            print("DuckDB connection closed.")