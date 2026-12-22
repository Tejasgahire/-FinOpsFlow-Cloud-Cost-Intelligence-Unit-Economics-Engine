"""Clean AWS and Azure billing exports without changing the source CSV files."""

from pathlib import Path
from decimal import Decimal, InvalidOperation
import math
import re
import sys

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


ROOT_DIR = Path(__file__).resolve().parent
PROCESSED_DIR = ROOT_DIR / "data" / "processed"

AWS_INPUT = ROOT_DIR / "AWS_original.csv"
AZURE_INPUT = ROOT_DIR / "Azure_original.csv"
AWS_OUTPUT = PROCESSED_DIR / "aws_cleaned.parquet"
AZURE_OUTPUT = PROCESSED_DIR / "azure_cleaned.parquet"

AWS_DATETIME_COLUMNS = ("BillingPeriodStart", "ChargePeriodStart")
AWS_NUMERIC_COLUMNS = ("ConsumedQuantity",)
AWS_COST_COLUMN = "BilledCost"
AZURE_DATE_COLUMNS = ("Date",)
AZURE_NUMERIC_COLUMNS = ("Quantity",)
AZURE_COST_COLUMN = "CostInBillingCurrency"

AWS_DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"
AZURE_DATE_FORMAT = "%m/%d/%Y"
AWS_DATETIME_PATTERN = r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}"
AZURE_DATE_PATTERN = r"[0-9]{2}/[0-9]{2}/[0-9]{4}"


def load_csv(path: Path, required_columns: tuple[str, ...]) -> pd.DataFrame:
    """Read a CSV as text first, preserving values until explicitly converted."""
    data = pd.read_csv(
        path,
        dtype="string",
        keep_default_na=False,
        skip_blank_lines=False,
    )

    missing_columns = [column for column in required_columns if column not in data]
    if missing_columns:
        raise ValueError(
            f"{path.name} is missing required columns: {', '.join(missing_columns)}"
        )

    # Treat empty and whitespace-only cells as nulls, including blank CSV rows.
    data = data.replace(r"^\s*$", pd.NA, regex=True)
    return data


def prepare_aws(data: pd.DataFrame) -> pd.DataFrame:
    """Convert the AWS date and numeric fields while retaining every row."""
    for column in AWS_DATETIME_COLUMNS:
        validate_date_format(data, column, AWS_DATETIME_PATTERN)
        data[column] = pd.to_datetime(
            data[column],
            format=AWS_DATETIME_FORMAT,
            errors="raise",
        )

    for column in AWS_NUMERIC_COLUMNS:
        data[column] = convert_numeric_column(data, column)

    data[AWS_COST_COLUMN] = convert_decimal_column(data, AWS_COST_COLUMN)
    return data


def prepare_azure(data: pd.DataFrame) -> pd.DataFrame:
    """Convert Azure dates to calendar dates and numeric fields to numbers."""
    for column in AZURE_DATE_COLUMNS:
        # .dt.date stores calendar dates, without a time or timezone.
        validate_date_format(data, column, AZURE_DATE_PATTERN)
        data[column] = pd.to_datetime(
            data[column],
            format=AZURE_DATE_FORMAT,
            errors="raise",
        ).dt.date

    for column in AZURE_NUMERIC_COLUMNS:
        data[column] = convert_numeric_column(data, column)

    data[AZURE_COST_COLUMN] = convert_decimal_column(data, AZURE_COST_COLUMN)
    return data


def validate_date_format(
    data: pd.DataFrame,
    column: str,
    pattern: str,
) -> None:
    """Reject nonblank date strings that do not match the required layout."""
    for source_row, value in zip(data["source_row_number"], data[column]):
        if pd.isna(value):
            continue
        if re.fullmatch(pattern, str(value)) is None:
            raise ValueError(
                f"Invalid date format in {column} at source row "
                f"{source_row}: {value!r}"
            )


def convert_numeric_column(data: pd.DataFrame, column: str) -> pd.Series:
    """Convert a numeric column and reject invalid or infinite values."""
    converted = pd.to_numeric(data[column], errors="raise")
    for position, (raw_value, number) in enumerate(
        zip(data[column], converted),
        start=1,
    ):
        source_row = data["source_row_number"].iloc[position - 1]
        if pd.isna(raw_value):
            continue
        if pd.isna(number):
            raise ValueError(
                f"Invalid numeric value in {column} at source row "
                f"{source_row}: {raw_value!r}"
            )
        if not math.isfinite(number):
            raise ValueError(
                f"Non-finite numeric value in {column} at source row "
                f"{source_row}: {raw_value!r}"
            )
    return converted


def convert_decimal_column(data: pd.DataFrame, column: str) -> pd.Series:
    """Convert cost strings to exact finite Decimal values, preserving nulls."""
    converted = []
    for source_row, raw_value in zip(data["source_row_number"], data[column]):
        if pd.isna(raw_value):
            converted.append(pd.NA)
            continue

        try:
            amount = Decimal(str(raw_value))
        except (InvalidOperation, ValueError) as error:
            raise ValueError(
                f"Invalid decimal value in {column} at source row "
                f"{source_row}: {raw_value!r}"
            ) from error

        if not amount.is_finite():
            raise ValueError(
                f"Non-finite decimal value in {column} at source row "
                f"{source_row}: {raw_value!r}"
            )
        converted.append(amount)

    return pd.Series(converted, index=data.index, dtype=object)


def decimal_arrow_type(values: pd.Series) -> pa.DataType:
    """Choose a PyArrow Decimal type large enough for every value in a column."""
    decimals = [value for value in values if isinstance(value, Decimal)]
    scale = max(
        (max(-value.as_tuple().exponent, 0) for value in decimals),
        default=0,
    )
    integer_digits = max(
        (
            max(len(value.as_tuple().digits) + value.as_tuple().exponent, 0)
            for value in decimals
            if not value.is_zero()
        ),
        default=0,
    )
    precision = max(1, scale, integer_digits + scale)

    if precision <= 38:
        return pa.decimal128(precision, scale)
    if precision <= 76:
        return pa.decimal256(precision, scale)
    raise ValueError(
        f"Decimal values require precision {precision}; "
        "PyArrow supports at most 76 digits."
    )


def write_parquet(data: pd.DataFrame, output_path: Path, cost_column: str) -> None:
    """Write all columns with an explicit PyArrow Decimal cost column."""
    arrays = []
    for column in data.columns:
        if column == cost_column:
            arrays.append(
                pa.array(
                    data[column].tolist(),
                    type=decimal_arrow_type(data[column]),
                    from_pandas=True,
                )
            )
        else:
            arrays.append(pa.Array.from_pandas(data[column]))

    table = pa.Table.from_arrays(arrays, names=data.columns.tolist())
    pq.write_table(table, output_path)


def print_summary(
    name: str,
    original_rows: int,
    data: pd.DataFrame,
    source_columns: list[str],
    quantity_column: str,
    cost_column: str,
) -> None:
    """Print row counts and data-quality metrics without changing the data."""
    # Exclude the unique traceability number so identical source rows still count
    # as duplicates.
    duplicate_rows = int(data[source_columns].duplicated().sum())
    negative_quantities = int((data[quantity_column] < 0).fillna(False).sum())
    negative_costs = sum(
        value < 0 for value in data[cost_column] if not pd.isna(value)
    )
    zero_cost_rows = sum(
        value == 0 for value in data[cost_column] if not pd.isna(value)
    )
    missing_values = data[source_columns].isna().sum()

    print(f"\n{name} summary")
    print(f"  Original rows:   {original_rows}")
    print(f"  Processed rows:  {len(data)}")
    print(f"  Duplicate rows retained: {duplicate_rows}")
    print(f"  Negative quantities:    {negative_quantities}")
    print(f"  Negative costs:          {negative_costs}")
    print(f"  Zero-cost rows:          {zero_cost_rows}")
    print("  Missing values by column:")
    for column, count in missing_values.items():
        print(f"    {column}: {int(count)}")


def process_file(
    input_path: Path,
    output_path: Path,
    required_columns: tuple[str, ...],
    prepare,
    name: str,
    quantity_column: str,
    cost_column: str,
) -> None:
    """Load, prepare, summarize, and save one billing export."""
    data = load_csv(input_path, required_columns)
    original_rows = len(data)
    source_columns = list(data.columns)

    # A one-based row number makes it easy to locate records in the source CSV.
    data.insert(0, "source_row_number", range(1, original_rows + 1))
    data = prepare(data)

    print_summary(
        name,
        original_rows,
        data,
        source_columns,
        quantity_column,
        cost_column,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_parquet(data, output_path, cost_column)
    print(f"  Saved: {output_path}")


def main() -> int:
    """Run both cleaning workflows and report actionable failures."""
    try:
        process_file(
            AWS_INPUT,
            AWS_OUTPUT,
            AWS_DATETIME_COLUMNS + AWS_NUMERIC_COLUMNS + (AWS_COST_COLUMN,),
            prepare_aws,
            "AWS",
            "ConsumedQuantity",
            AWS_COST_COLUMN,
        )
        process_file(
            AZURE_INPUT,
            AZURE_OUTPUT,
            AZURE_DATE_COLUMNS + AZURE_NUMERIC_COLUMNS + (AZURE_COST_COLUMN,),
            prepare_azure,
            "Azure",
            "Quantity",
            AZURE_COST_COLUMN,
        )
    except FileNotFoundError as error:
        print(f"Input file not found: {error.filename}", file=sys.stderr)
        return 1
    except (pd.errors.EmptyDataError, pd.errors.ParserError) as error:
        print(f"Could not read a source CSV: {error}", file=sys.stderr)
        return 1
    except (ValueError, TypeError) as error:
        print(f"Could not clean the billing data: {error}", file=sys.stderr)
        return 1
    except (ImportError, OSError) as error:
        print(f"Could not save the Parquet output: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
