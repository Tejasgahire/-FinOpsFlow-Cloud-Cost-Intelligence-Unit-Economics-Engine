"""
Validate cleaned AWS and Azure Parquet files against their original CSV files.

This script is read-only. It does not normalize FOCUS fields, edit records,
remove duplicates, or write any input or processed data.

The cleaned files are expected at one of these locations:
    data/processed/AWS_cleaned.parquet
    data/processed/Azure_cleaned.parquet

Each cleaned file should include every original source column and a unique
integer source_row_number column numbered from 1 through the original row
count. source_row_number 1 means the first CSV data row, not the header row.
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable, Sequence

import pyarrow as pa
import pyarrow.parquet as pq


AWS_SOURCE_COLUMNS = [
    "ProviderName",
    "BillingPeriodStart",
    "ChargePeriodStart",
    "ServiceName",
    "ServiceCategory",
    "RegionName",
    "ResourceId",
    "ChargeCategory",
    "ConsumedQuantity",
    "ConsumedUnit",
    "BilledCost",
    "BillingCurrency",
]

AZURE_SOURCE_COLUMNS = [
    "SubscriptionId",
    "ResourceGroup",
    "ResourceLocation",
    "Date",
    "ProductName",
    "MeterCategory",
    "MeterName",
    "Quantity",
    "UnitOfMeasure",
    "CostInBillingCurrency",
    "BillingCurrencyCode",
    "ChargeType",
]


class Validator:
    """Collect PASS/FAIL results and print a beginner-friendly report."""

    def __init__(self) -> None:
        self.failed = False

    def check(self, passed: bool, name: str, explanation: str) -> None:
        status = "PASS" if passed else "FAIL"
        if not passed:
            self.failed = True
        print(f"{status}: {name}")
        print(f"  {explanation}")


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    """Read a CSV without changing or filling in any values."""
    with path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        fieldnames = reader.fieldnames or []
        rows = list(reader)
    return fieldnames, rows


def find_cleaned_file(explicit: str | None, candidates: Sequence[Path]) -> Path | None:
    """Use an explicit path, or find the first existing conventional path."""
    if explicit:
        return Path(explicit).expanduser()

    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def missing_in_csv(rows: Iterable[dict[str, str]], column: str) -> int:
    return sum(
        row.get(column) is None or str(row.get(column, "")).strip() == ""
        for row in rows
    )


def missing_in_parquet(column_values: Iterable[object]) -> int:
    return sum(value is None for value in column_values)


def decimal_from_csv(value: str) -> Decimal:
    """Parse a source CSV number exactly, including scientific notation."""
    if value is None or str(value).strip() == "":
        raise InvalidOperation
    return Decimal(str(value).strip())


def decimal_from_parquet(value: object) -> Decimal:
    """Convert a Parquet decimal value without floating-point rounding."""
    if value is None:
        raise InvalidOperation
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def canonical_source_value(
    column: str,
    value: object,
) -> tuple[str, object]:
    """
    Make CSV and Parquet values comparable for duplicate and missing checks.

    Text and blank values stay textual. Numeric source columns use Decimal.
    AWS timestamps use ISO text. Azure Date remains a date, not a timestamp.
    """
    if value is None:
        return ("missing", None)

    text = str(value).strip()
    if text == "":
        return ("missing", None)

    numeric_columns = {
        "ConsumedQuantity",
        "BilledCost",
        "Quantity",
        "CostInBillingCurrency",
    }
    if column in numeric_columns:
        try:
            return ("decimal", decimal_from_csv(text))
        except (InvalidOperation, ValueError):
            return ("text", text)

    if isinstance(value, (datetime, date)):
        if isinstance(value, datetime):
            return ("datetime", value.isoformat())
        return ("date", value.isoformat())

    if column in {"BillingPeriodStart", "ChargePeriodStart"}:
        try:
            parsed = datetime.strptime(text, "%Y-%m-%d %H:%M:%S")
            return ("datetime", parsed.isoformat())
        except ValueError:
            return ("text", text)

    if column == "Date":
        try:
            parsed = datetime.strptime(text, "%m/%d/%Y").date()
            return ("date", parsed.isoformat())
        except ValueError:
            return ("text", text)

    return ("text", text)


def canonical_comparison_value(
    column: str,
    value: object,
    quantity_column: str,
    cost_column: str,
) -> tuple[str, object]:
    """Normalize one value for the complete row-by-row comparison."""
    if value is None:
        return ("missing", None)

    if isinstance(value, str) and value.strip() == "":
        return ("missing", None)

    if column in {quantity_column, cost_column}:
        try:
            if isinstance(value, Decimal):
                return ("decimal", value)
            return ("decimal", Decimal(str(value).strip()))
        except (InvalidOperation, ValueError):
            return ("text", str(value).strip())

    if column in {"BillingPeriodStart", "ChargePeriodStart"}:
        if isinstance(value, datetime):
            return ("datetime", value.replace(tzinfo=None))
        if isinstance(value, date):
            return ("datetime", datetime.combine(value, datetime.min.time()))

        text = str(value).strip()
        try:
            return ("datetime", datetime.strptime(text, "%Y-%m-%d %H:%M:%S"))
        except ValueError:
            return ("text", text)

    if column == "Date":
        if isinstance(value, datetime):
            return ("date", value.date())
        if isinstance(value, date):
            return ("date", value)

        text = str(value).strip()
        try:
            return ("date", datetime.strptime(text, "%m/%d/%Y").date())
        except ValueError:
            try:
                return ("date", date.fromisoformat(text))
            except ValueError:
                return ("text", text)

    return ("text", str(value))


def validate_complete_row_comparison(
    validator: Validator,
    provider: str,
    csv_rows: Sequence[dict[str, str]],
    table: pa.Table,
    source_columns: Sequence[str],
    quantity_column: str,
    cost_column: str,
) -> None:
    """Compare every source column for every source_row_number."""
    source_row_numbers = table.column("source_row_number").to_pylist()
    row_map = dict(zip(source_row_numbers, range(table.num_rows)))
    mismatch_count = 0

    for source_row_number, csv_row in enumerate(csv_rows, start=1):
        if source_row_number not in row_map:
            mismatch_count += 1
            print(
                f"FAIL: {provider}: source row {source_row_number}, column <row mapping>: "
                "corresponding cleaned record is missing."
            )
            continue

        processed_index = row_map[source_row_number]

        for column in source_columns:
            if column not in table.column_names:
                continue

            csv_value = csv_row.get(column)
            parquet_value = table.column(column).to_pylist()[processed_index]
            original_value = canonical_comparison_value(
                column, csv_value, quantity_column, cost_column
            )
            processed_value = canonical_comparison_value(
                column, parquet_value, quantity_column, cost_column
            )

            if original_value != processed_value:
                mismatch_count += 1
                print(
                    f"FAIL: {provider}: source row {source_row_number}, column {column}: "
                    f"original={csv_value!r}, processed={parquet_value!r}"
                )

    validator.check(
        mismatch_count == 0,
        f"{provider}: complete row-by-row source comparison",
        (
            "Every original source column matches its corresponding cleaned record."
            if mismatch_count == 0
            else f"Found {mismatch_count} source record mismatch(es)."
        ),
    )


def validate_source_row_numbers(
    validator: Validator,
    table: pa.Table,
    original_row_count: int,
    provider: str,
) -> list[int] | None:
    name = f"{provider}: source_row_number"
    if "source_row_number" not in table.column_names:
        validator.check(False, name, "The required source_row_number column is missing.")
        return None

    values = table.column("source_row_number").to_pylist()
    valid_integers = [
        value
        for value in values
        if isinstance(value, int) and not isinstance(value, bool)
    ]

    if len(valid_integers) != len(values):
        validator.check(
            False,
            name,
            f"Every source_row_number must be an integer; found {len(values) - len(valid_integers)} invalid values.",
        )
        return None

    expected = list(range(1, original_row_count + 1))
    unique_count = len(set(valid_integers))
    valid_sequence = sorted(valid_integers) == expected

    validator.check(
        len(valid_integers) == original_row_count
        and unique_count == original_row_count
        and valid_sequence,
        name,
        (
            f"Found {len(valid_integers)} integer values; expected {original_row_count} unique values "
            f"from 1 through {original_row_count}."
        ),
    )
    return valid_integers if valid_sequence and unique_count == original_row_count else None


def validate_provider(
    validator: Validator,
    provider: str,
    csv_path: Path,
    parquet_path: Path | None,
    source_columns: Sequence[str],
    quantity_column: str,
    cost_column: str,
    expected_row_count: int,
) -> None:
    """Run all validation checks for one provider."""
    validator.check(
        csv_path.exists(),
        f"{provider}: original CSV exists",
        f"Checked {csv_path}.",
    )
    validator.check(
        parquet_path is not None and parquet_path.exists(),
        f"{provider}: cleaned Parquet exists",
        f"Checked {parquet_path if parquet_path else 'no discovered or supplied Parquet path'}.",
    )

    if not csv_path.exists() or parquet_path is None or not parquet_path.exists():
        return

    try:
        csv_fieldnames, csv_rows = read_csv(csv_path)
    except Exception as exc:
        validator.check(False, f"{provider}: original CSV readable", str(exc))
        return

    try:
        table = pq.read_table(parquet_path)
    except Exception as exc:
        validator.check(False, f"{provider}: cleaned Parquet readable", str(exc))
        return

    validator.check(
        len(csv_rows) == expected_row_count,
        f"{provider}: original row count",
        f"Found {len(csv_rows)} original data rows; expected {expected_row_count}.",
    )
    validator.check(
        table.num_rows == len(csv_rows),
        f"{provider}: processed row count",
        f"Found {table.num_rows} processed rows; original file has {len(csv_rows)} rows.",
    )
    validator.check(
        table.num_rows == expected_row_count,
        f"{provider}: expected processed row count",
        f"Found {table.num_rows} processed rows; expected {expected_row_count}.",
    )

    missing_csv_columns = [column for column in source_columns if column not in csv_fieldnames]
    validator.check(
        not missing_csv_columns,
        f"{provider}: original source schema",
        (
            "All expected original source columns are present."
            if not missing_csv_columns
            else f"Missing from original CSV: {missing_csv_columns}."
        ),
    )

    missing_parquet_columns = [
        column for column in source_columns if column not in table.column_names
    ]
    validator.check(
        not missing_parquet_columns,
        f"{provider}: source columns retained in Parquet",
        (
            "All original source columns are present in the cleaned Parquet."
            if not missing_parquet_columns
            else f"Missing from processed Parquet: {missing_parquet_columns}."
        ),
    )

    source_row_numbers = validate_source_row_numbers(
        validator, table, len(csv_rows), provider
    )

    if source_row_numbers is not None:
        validate_complete_row_comparison(
            validator,
            provider,
            csv_rows,
            table,
            source_columns,
            quantity_column,
            cost_column,
        )

    for column in source_columns:
        if column not in csv_fieldnames or column not in table.column_names:
            continue
        csv_missing = missing_in_csv(csv_rows, column)
        parquet_missing = missing_in_parquet(table.column(column).to_pylist())
        validator.check(
            csv_missing == parquet_missing,
            f"{provider}: missing values preserved for {column}",
            f"Original missing count: {csv_missing}; processed missing count: {parquet_missing}.",
        )

    if source_row_numbers is not None:
        row_map = dict(zip(source_row_numbers, range(table.num_rows)))
        original_duplicates = Counter(
            tuple(
                canonical_source_value(column, row.get(column))
                for column in source_columns
            )
            for row in csv_rows
        )
        processed_duplicates = Counter(
            tuple(
                canonical_source_value(
                    column,
                    table.column(column).to_pylist()[row_map[source_row_number]],
                )
                for column in source_columns
            )
            for source_row_number in sorted(row_map)
        )
        original_extra_duplicate_rows = sum(
            count - 1 for count in original_duplicates.values() if count > 1
        )
        processed_extra_duplicate_rows = sum(
            count - 1 for count in processed_duplicates.values() if count > 1
        )
        validator.check(
            original_extra_duplicate_rows == processed_extra_duplicate_rows,
            f"{provider}: exact duplicate rows preserved",
            (
                f"Original extra duplicate rows: {original_extra_duplicate_rows}; "
                f"processed extra duplicate rows: {processed_extra_duplicate_rows}. "
                "Duplicate counts are compared across all original source columns."
            ),
        )

    original_quantity_negatives = 0
    processed_quantity_negatives = 0
    original_cost_negatives = 0
    processed_cost_negatives = 0
    original_zero_costs = 0
    processed_zero_costs = 0
    quantity_values_match = True
    cost_values_match = True
    negative_quantity_values_match = True
    negative_cost_values_match = True
    zero_cost_values_match = True

    if quantity_column in table.column_names and cost_column in table.column_names:
        processed_quantity = table.column(quantity_column).to_pylist()
        processed_cost = table.column(cost_column).to_pylist()

        row_numbers = (
            table.column("source_row_number").to_pylist()
            if "source_row_number" in table.column_names
            else []
        )
        row_map = (
            dict(zip(row_numbers, range(table.num_rows)))
            if source_row_numbers is not None
            else {}
        )

        if source_row_numbers is not None:
            for source_row_number, csv_row in enumerate(csv_rows, start=1):
                processed_index = row_map[source_row_number]

                original_quantity_text = csv_row.get(quantity_column)
                processed_quantity_value = processed_quantity[processed_index]
                try:
                    original_quantity = (
                        decimal_from_csv(original_quantity_text)
                        if original_quantity_text and str(original_quantity_text).strip()
                        else None
                    )
                except (InvalidOperation, ValueError):
                    original_quantity = None
                processed_quantity_decimal = (
                    decimal_from_parquet(processed_quantity_value)
                    if processed_quantity_value is not None
                    else None
                )
                if original_quantity is not None and original_quantity < 0:
                    original_quantity_negatives += 1
                    if original_quantity != processed_quantity_decimal:
                        negative_quantity_values_match = False
                if processed_quantity_decimal is not None and processed_quantity_decimal < 0:
                    processed_quantity_negatives += 1
                if original_quantity is not None and processed_quantity_decimal is not None:
                    if original_quantity != processed_quantity_decimal:
                        quantity_values_match = False

                original_cost_text = csv_row.get(cost_column)
                processed_cost_value = processed_cost[processed_index]
                try:
                    original_cost = decimal_from_csv(original_cost_text)
                except (InvalidOperation, ValueError):
                    original_cost = None
                processed_cost_decimal = (
                    decimal_from_parquet(processed_cost_value)
                    if processed_cost_value is not None
                    else None
                )
                if original_cost is not None and original_cost < 0:
                    original_cost_negatives += 1
                    if original_cost != processed_cost_decimal:
                        negative_cost_values_match = False
                if processed_cost_decimal is not None and processed_cost_decimal < 0:
                    processed_cost_negatives += 1
                if original_cost is not None and original_cost == 0:
                    original_zero_costs += 1
                    if processed_cost_decimal != Decimal("0"):
                        zero_cost_values_match = False
                if processed_cost_decimal is not None and processed_cost_decimal == 0:
                    processed_zero_costs += 1
                if original_cost is not None and processed_cost_decimal is not None:
                    if original_cost != processed_cost_decimal:
                        cost_values_match = False

    validator.check(
        original_quantity_negatives == processed_quantity_negatives
        and negative_quantity_values_match,
        f"{provider}: negative quantities preserved",
        (
            f"Original negative quantity count: {original_quantity_negatives}; "
            f"processed: {processed_quantity_negatives}. "
            "Negative values must match exactly."
        ),
    )
    validator.check(
        original_cost_negatives == processed_cost_negatives
        and negative_cost_values_match,
        f"{provider}: negative costs preserved",
        (
            f"Original negative cost count: {original_cost_negatives}; "
            f"processed: {processed_cost_negatives}. "
            "Negative values must match exactly."
        ),
    )
    validator.check(
        original_zero_costs == processed_zero_costs
        and zero_cost_values_match,
        f"{provider}: zero-cost records preserved",
        (
            f"Original zero-cost count: {original_zero_costs}; "
            f"processed: {processed_zero_costs}. "
            "Zero-cost values must remain zero."
        ),
    )

    validator.check(
        quantity_values_match,
        f"{provider}: quantity values preserved exactly",
        (
            "Every original quantity that has a corresponding processed row matches exactly."
            if quantity_values_match
            else "One or more quantity values changed or could not be matched exactly."
        ),
    )

    schema = table.schema

    if provider == "AWS":
        for column in ("BillingPeriodStart", "ChargePeriodStart"):
            field = schema.field(column) if column in schema.names else None
            is_timestamp = field is not None and pa.types.is_timestamp(field.type)
            validator.check(
                is_timestamp,
                f"AWS: {column} uses a timestamp date type",
                (
                    f"{column} Arrow type: {field.type}."
                    if field is not None
                    else f"{column} is missing from the Parquet schema."
                ),
            )
    else:
        field = schema.field("Date") if "Date" in schema.names else None
        is_date = (
            field is not None
            and (
                pa.types.is_date32(field.type)
                or pa.types.is_date64(field.type)
            )
        )
        validator.check(
            is_date,
            "Azure: Date uses a calendar date type",
            (
                f"Date Arrow type: {field.type}; date32 or date64 is required."
                if field is not None
                else "Date is missing from the Parquet schema."
            ),
        )

    cost_field = schema.field(cost_column) if cost_column in schema.names else None
    is_decimal = cost_field is not None and pa.types.is_decimal(cost_field.type)
    validator.check(
        is_decimal,
        f"{provider}: {cost_column} uses an Arrow decimal type",
        (
            f"{cost_column} Arrow type: {cost_field.type}."
            if cost_field is not None
            else f"{cost_column} is missing from the Parquet schema."
        ),
    )

    validator.check(
        cost_values_match,
        f"{provider}: cost values match exactly",
        (
            "Every original cost that has a corresponding processed row matches exactly "
            "with no rounding."
            if cost_values_match
            else "One or more cost values changed or could not be matched exactly."
        ),
    )


def main() -> int:
    base = Path(__file__).resolve().parent

    parser = argparse.ArgumentParser(
        description="Validate cleaned AWS/Azure Parquet files against original CSV files."
    )
    parser.add_argument("--aws-csv", default=str(base / "AWS_original.csv"))
    parser.add_argument("--azure-csv", default=str(base / "Azure_original.csv"))
    parser.add_argument("--aws-parquet")
    parser.add_argument("--azure-parquet")
    args = parser.parse_args()

    aws_csv = Path(args.aws_csv).expanduser()
    azure_csv = Path(args.azure_csv).expanduser()

    aws_parquet = find_cleaned_file(
        args.aws_parquet,
        [
            base / "data" / "processed" / "aws_cleaned.parquet",
        ],
    )
    azure_parquet = find_cleaned_file(
        args.azure_parquet,
        [
            base / "data" / "processed" / "azure_cleaned.parquet",
        ],
    )

    validator = Validator()

    print("FinOpsFlow cleaned-data validation")
    print("=" * 44)

    validate_provider(
        validator,
        "AWS",
        aws_csv,
        aws_parquet,
        AWS_SOURCE_COLUMNS,
        "ConsumedQuantity",
        "BilledCost",
        1500,
    )
    validate_provider(
        validator,
        "Azure",
        azure_csv,
        azure_parquet,
        AZURE_SOURCE_COLUMNS,
        "Quantity",
        "CostInBillingCurrency",
        1500,
    )

    print("=" * 44)
    if validator.failed:
        print("RESULT: FAIL - one or more validation checks failed.")
        return 1

    print("RESULT: PASS - all validation checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
