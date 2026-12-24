import pyarrow.parquet as pq
from pathlib import Path

# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Parquet dataset locations
PARQUET_FILES = {
    "AWS Cleaned": BASE_DIR / "data/processed/aws_cleaned.parquet",
    "Azure Cleaned": BASE_DIR / "data/processed/azure_cleaned.parquet",
    "AWS FOCUS": BASE_DIR / "data/normalized/aws_focus.parquet",
    "Azure FOCUS": BASE_DIR / "data/normalized/azure_focus.parquet",
    "Combined FOCUS": BASE_DIR / "data/normalized/focus_normalized.parquet"
}


def inspect_parquet(name, file_path):

    print("\n" + "=" * 65)
    print(f"DATASET: {name}")
    print("=" * 65)

    if not file_path.exists():
        print(f"ERROR: File not found: {file_path}")
        return

    table = pq.read_table(file_path)
    dataframe = table.to_pandas()

    print(f"File: {file_path.name}")
    print(f"Total Rows: {table.num_rows}")
    print(f"Total Columns: {table.num_columns}")

    print("\nCOLUMN INFORMATION:")
    print(table.schema)

    print("\nMISSING VALUES:")
    print(dataframe.isnull().sum())

    print("\nDUPLICATE ROWS:")
    print(dataframe.duplicated().sum())

    print("\nSAMPLE RECORDS:")
    print(dataframe.head(3).to_string(index=False))


def inspect_all_datasets():

    print("\nFINOPSFLOW - PARQUET DATA INSPECTION")

    for name, file_path in PARQUET_FILES.items():
        inspect_parquet(name, file_path)


if __name__ == "__main__":
    inspect_all_datasets()