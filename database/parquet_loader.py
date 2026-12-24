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
    db = DuckDBManager()

    try:
        print("\nFINOPSFLOW - DUCKDB PARQUET INTEGRATION")

        for table_name, file_path in PARQUET_TABLES.items():

            if not file_path.exists():
                raise FileNotFoundError(f"Missing file: {file_path}")

            parquet_path = file_path.as_posix()

            query = f"""
                CREATE OR REPLACE TABLE {table_name} AS
                SELECT * FROM read_parquet('{parquet_path}')
            """

            db.execute_query(query)

            count = db.fetch_all(
                f"SELECT COUNT(*) FROM {table_name}"
            )[0][0]

            print(f"{table_name}: {count} records loaded successfully.")

        print("\nAll five datasets loaded successfully.")

    finally:
        db.close()


if __name__ == "__main__":
    load_parquet_files()