from pathlib import Path
from database.duckdb_manager import DuckDBManager

BASE_DIR = Path(__file__).resolve().parent.parent

PARQUET_TABLES = {
    "aws_cleaned": BASE_DIR / "data/processed/aws_cleaned.parquet",
    "azure_cleaned": BASE_DIR / "data/processed/azure_cleaned.parquet",
    "aws_focus": BASE_DIR / "data/normalized/aws_focus.parquet",
    "azure_focus": BASE_DIR / "data/normalized/azure_focus.parquet",
    "focus_normalized": BASE_DIR / "data/normalized/focus_normalized.parquet"
}


def load_parquet_files():
    """Load all Parquet datasets into DuckDB safely."""

    print("\nFINOPSFLOW - DUCKDB PARQUET INTEGRATION")

    # Validate all files before modifying database tables.
    missing_files = [
        str(file_path)
        for file_path in PARQUET_TABLES.values()
        if not file_path.is_file()
    ]

    if missing_files:
        raise FileNotFoundError(
            "Missing Parquet files:\n" + "\n".join(missing_files)
        )

    with DuckDBManager() as db:
        try:
            db.execute_query("BEGIN TRANSACTION")

            for table_name, file_path in PARQUET_TABLES.items():

                db.execute_query(
                    f"""
                    CREATE OR REPLACE TABLE {table_name} AS
                    SELECT * FROM read_parquet(?)
                    """,
                    [str(file_path)]
                )

                count = db.fetch_all(
                    f"SELECT COUNT(*) FROM {table_name}"
                )[0][0]

                print(
                    f"{table_name}: "
                    f"{count} records loaded successfully."
                )

            db.execute_query("COMMIT")

            print("\nAll five datasets loaded successfully.")

        except Exception:
            db.execute_query("ROLLBACK")
            raise


if __name__ == "__main__":
    load_parquet_files()