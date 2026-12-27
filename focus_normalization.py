"""Create a traceable, partial FOCUS 1.5-shaped dataset from cleaned billing data.

Unapproved mappings remain null. This script does not claim FOCUS compliance.
"""

from __future__ import annotations

import re
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq


ROOT_DIR = Path(__file__).resolve().parent
AWS_INPUT = ROOT_DIR / "data" / "processed" / "aws_cleaned.parquet"
AZURE_INPUT = ROOT_DIR / "data" / "processed" / "azure_cleaned.parquet"
OUTPUT_DIR = ROOT_DIR / "data" / "normalized"
AWS_OUTPUT = OUTPUT_DIR / "aws_focus.parquet"
AZURE_OUTPUT = OUTPUT_DIR / "azure_focus.parquet"
COMBINED_OUTPUT = OUTPUT_DIR / "focus_normalized.parquet"

SOURCE_COLUMNS = {
    "AWS": (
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
    ),
    "Azure": (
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
    ),
}

# BilledCost is a candidate mapping: copying the source value does not prove that
# it satisfies every FOCUS invoicing, currency, and covered-charge requirement.
# Other uncertain source-to-FOCUS mappings are intentionally left null.
SOURCE_MAPPINGS = {
    "AWS": {
        "ServiceName": "ServiceName",
        "BilledCost": "BilledCost",
    },
    "Azure": {
        "BilledCost": "CostInBillingCurrency",
    },
}

MANDATORY_FIELDS = (
    "BilledCost",
    "BillingAccountId",
    "BillingAccountName",
    "BillingCurrency",
    "BillingPeriodEnd",
    "BillingPeriodStart",
    "ChargeCategory",
    "ChargeClass",
    "ChargeDescription",
    "ChargePeriodEnd",
    "ChargePeriodStart",
    "ContractedCost",
    "EffectiveCost",
    "HostProviderName",
    "InvoiceIssuerName",
    "ListCost",
    "PricingQuantity",
    "PricingUnit",
    "ServiceCategory",
    "ServiceName",
    "ServiceProviderName",
)

NON_NULL_MANDATORY_FIELDS = (
    "BilledCost",
    "BillingAccountId",
    "BillingCurrency",
    "BillingPeriodEnd",
    "BillingPeriodStart",
    "ChargeCategory",
    "ChargePeriodEnd",
    "ChargePeriodStart",
    "ContractedCost",
    "EffectiveCost",
    "InvoiceIssuerName",
    "ListCost",
    "ServiceCategory",
    "ServiceName",
    "ServiceProviderName",
)

CONDITIONAL_FIELDS = (
    "ConsumedQuantity",
    "ConsumedUnit",
    "RegionId",
    "RegionName",
    "ResourceId",
    "ResourceName",
    "SkuId",
    "SkuMeter",
    "SkuPriceDetails",
    "SkuPriceId",
    "ContractedUnitPrice",
    "ListUnitPrice",
    "SubAccountId",
    "SubAccountName",
)

STRING_FIELDS = (
    "BillingAccountId",
    "BillingAccountName",
    "BillingCurrency",
    "ChargeCategory",
    "ChargeClass",
    "ChargeDescription",
    "HostProviderName",
    "InvoiceIssuerName",
    "PricingUnit",
    "ServiceCategory",
    "ServiceName",
    "ServiceProviderName",
    "ConsumedUnit",
    "RegionId",
    "RegionName",
    "ResourceId",
    "ResourceName",
    "SkuId",
    "SkuMeter",
    "SkuPriceId",
    "SubAccountId",
    "SubAccountName",
)

TIMESTAMP_FIELDS = (
    "BillingPeriodEnd",
    "BillingPeriodStart",
    "ChargePeriodEnd",
    "ChargePeriodStart",
)

DECIMAL_FIELDS = (
    "BilledCost",
    "ContractedCost",
    "EffectiveCost",
    "ListCost",
    "PricingQuantity",
    "ConsumedQuantity",
    "ContractedUnitPrice",
    "ListUnitPrice",
)

FOCUS_FIELD_ORDER = (
    *MANDATORY_FIELDS,
    *CONDITIONAL_FIELDS,
)


def load_source(provider: str, path: Path) -> pa.Table:
    if not path.is_file():
        raise FileNotFoundError(f"{provider} cleaned Parquet not found: {path}")

    table = pq.read_table(path)
    required = ("source_row_number", *SOURCE_COLUMNS[provider])
    missing = [column for column in required if column not in table.column_names]
    if missing:
        raise ValueError(f"{provider} Parquet is missing required columns: {missing}")

    row_numbers = table.column("source_row_number").to_pylist()
    valid_rows = [
        value
        for value in row_numbers
        if isinstance(value, int) and not isinstance(value, bool)
    ]
    expected_rows = list(range(1, table.num_rows + 1))
    if valid_rows != row_numbers or sorted(valid_rows) != expected_rows:
        raise ValueError(
            f"{provider} source_row_number must be unique integers from 1 through "
            f"{table.num_rows}."
        )

    cost_column = SOURCE_MAPPINGS[provider]["BilledCost"]
    if not pa.types.is_decimal(table.schema.field(cost_column).type):
        raise TypeError(
            f"{provider} source cost {cost_column} must use an Arrow Decimal type."
        )
    return table


def common_decimal_type(tables: dict[str, pa.Table]) -> pa.DataType:
    scales = []
    integer_digits = []
    for provider, table in tables.items():
        source_cost = SOURCE_MAPPINGS[provider]["BilledCost"]
        cost_type = table.schema.field(source_cost).type
        if not pa.types.is_decimal(cost_type):
            raise TypeError(f"{provider} source cost must use an Arrow Decimal type.")
        scales.append(cost_type.scale)
        integer_digits.append(cost_type.precision - cost_type.scale)

    scale = max(scales)
    precision = max(integer_digits) + scale
    if precision <= 38:
        return pa.decimal128(max(precision, 1), scale)
    if precision <= 76:
        return pa.decimal256(precision, scale)
    raise ValueError(f"Source costs require unsupported Decimal precision {precision}.")


def focus_field_types(decimal_type: pa.DataType) -> dict[str, pa.DataType]:
    types: dict[str, pa.DataType] = {}
    types.update({name: pa.string() for name in STRING_FIELDS})
    types.update({name: pa.timestamp("us") for name in TIMESTAMP_FIELDS})
    types.update({name: decimal_type for name in DECIMAL_FIELDS})
    types["SkuPriceDetails"] = pa.json_(pa.string())
    types["source_provider_dataset"] = pa.string()
    types["source_row_number"] = pa.int64()
    return types


def source_extension_name(provider: str, column: str) -> str:
    snake_case = re.sub(r"(?<!^)(?=[A-Z])", "_", column).lower()
    return f"x_{provider.lower()}_{snake_case}"


def build_table(
    provider: str,
    source: pa.Table,
    field_types: dict[str, pa.DataType],
    extension_types: dict[str, pa.DataType],
) -> pa.Table:
    row_count = source.num_rows
    arrays: list[pa.Array] = []
    names: list[str] = []

    for field in FOCUS_FIELD_ORDER:
        source_column = SOURCE_MAPPINGS[provider].get(field)
        values: list[Any]
        if source_column is None:
            values = [None] * row_count
        else:
            values = source.column(source_column).to_pylist()
        arrays.append(
            pa.array(values, type=field_types[field], from_pandas=True)
        )
        names.append(field)

    arrays.append(
        pa.array([provider] * row_count, type=field_types["source_provider_dataset"])
    )
    names.append("source_provider_dataset")
    arrays.append(source.column("source_row_number"))
    names.append("source_row_number")

    source_names = {
        source_extension_name(provider, column): column
        for column in SOURCE_COLUMNS[provider]
    }
    for extension_name, data_type in extension_types.items():
        source_column = source_names.get(extension_name)
        if source_column is None:
            arrays.append(pa.nulls(row_count, type=data_type))
        else:
            arrays.append(source.column(source_column).cast(data_type))
        names.append(extension_name)

    return pa.Table.from_arrays(arrays, names=names)


def validate_decimal_values(
    label: str,
    source_values: list[object],
    output_values: list[object],
    preserve_scale: bool,
) -> None:
    if len(source_values) != len(output_values):
        raise ValueError(f"{label} Decimal value counts differ.")

    for row_index, (source_value, output_value) in enumerate(
        zip(source_values, output_values),
        start=1,
    ):
        if source_value is None or output_value is None:
            if source_value is not output_value:
                raise ValueError(f"{label} null value changed at row {row_index}.")
            continue
        if not isinstance(source_value, Decimal) or not isinstance(
            output_value, Decimal
        ):
            raise TypeError(f"{label} values must remain Decimal.")
        if source_value != output_value:
            raise ValueError(f"{label} numeric value changed at row {row_index}.")
        if preserve_scale and source_value.as_tuple() != output_value.as_tuple():
            raise ValueError(
                f"{label} Decimal representation changed at row {row_index}."
            )


def validate_source_preservation(
    provider: str,
    source: pa.Table,
    normalized: pa.Table,
) -> None:
    if source.num_rows != normalized.num_rows:
        raise ValueError(f"{provider} normalization changed the source row count.")

    if not source.column("source_row_number").equals(
        normalized.column("source_row_number")
    ):
        raise ValueError(f"{provider} source_row_number values were not preserved.")

    for source_column in SOURCE_COLUMNS[provider]:
        extension = source_extension_name(provider, source_column)
        if extension not in normalized.column_names:
            raise ValueError(f"{provider} source extension is missing: {extension}")
        source_values = source.column(source_column).to_pylist()
        extension_values = normalized.column(extension).to_pylist()
        source_type = source.schema.field(source_column).type
        extension_type = normalized.schema.field(extension).type
        if source_type != extension_type:
            raise ValueError(f"{provider} source extension type changed: {extension}.")
        if pa.types.is_decimal(source_type):
            validate_decimal_values(
                f"{provider} source extension {extension}",
                source_values,
                extension_values,
                preserve_scale=True,
            )
        elif not source.column(source_column).equals(normalized.column(extension)):
            raise ValueError(
                f"{provider} source values changed in extension {extension}."
            )

        mapped_field = next(
            (
                field
                for field, column in SOURCE_MAPPINGS[provider].items()
                if column == source_column
            ),
            None,
        )
        if mapped_field == "BilledCost":
            output_values = normalized.column(mapped_field).to_pylist()
            validate_decimal_values(
                f"{provider} candidate BilledCost mapping",
                source_values,
                output_values,
                preserve_scale=False,
            )


def report_focus_gaps(normalized: pa.Table) -> None:
    print("FOCUS 1.5 mandatory-field assessment:")
    for field in MANDATORY_FIELDS:
        if field not in normalized.column_names:
            print(f"  GAP: mandatory column missing: {field}")
            continue
        null_count = normalized.column(field).null_count
        blank_count = 0
        whitespace_count = 0
        if field in STRING_FIELDS:
            values = normalized.column(field).to_pylist()
            blank_count = sum(value == "" for value in values if isinstance(value, str))
            whitespace_count = sum(
                value != "" and value.isspace()
                for value in values
                if isinstance(value, str)
            )
        if field in NON_NULL_MANDATORY_FIELDS and (
            null_count or blank_count or whitespace_count
        ):
            print(
                f"  GAP: {field} has {null_count} Arrow null(s), {blank_count} "
                f"blank string(s), and {whitespace_count} whitespace-only string(s); "
                "FOCUS requires non-null values."
            )
        elif field == "HostProviderName":
            print(
                f"  PENDING: {field}; Arrow nulls: {null_count}, blank strings: "
                f"{blank_count}, whitespace-only strings: {whitespace_count}"
            )
        else:
            details = f"Arrow nulls: {null_count}"
            if field in STRING_FIELDS:
                details += (
                    f", blank strings: {blank_count}, "
                    f"whitespace-only strings: {whitespace_count}"
                )
            print(f"  PRESENT: {field}; {details}")

    print(
        "  PENDING: HostProviderName requires case-specific validation of permitted "
        "nulls and matching to ServiceProviderName."
    )
    print(
        "  PENDING: timestamp candidates remain unmapped until timezone conventions "
        "are approved; period-end timestamps also lack source fields."
    )
    print(
        "  CANDIDATE: BilledCost numeric values are compared exactly; source Decimal "
        "scale is retained in extensions. This does not prove FOCUS invoicing or "
        "covered-charge semantics."
    )
    print(
        "FOCUS 1.5 compliance is NOT claimed. Conditional operating-model "
        "requirements and pending mappings require separate confirmation."
    )


def main() -> int:
    try:
        sources = {
            "AWS": load_source("AWS", AWS_INPUT),
            "Azure": load_source("Azure", AZURE_INPUT),
        }
        decimal_type = common_decimal_type(sources)
        field_types = focus_field_types(decimal_type)

        extension_types = {
            source_extension_name(provider, column): sources[provider].schema.field(
                column
            ).type
            for provider in SOURCE_COLUMNS
            for column in SOURCE_COLUMNS[provider]
        }

        aws_output = build_table(
            "AWS", sources["AWS"], field_types, extension_types
        )
        azure_output = build_table(
            "Azure", sources["Azure"], field_types, extension_types
        )
        aws_combined = build_table(
            "AWS", sources["AWS"], field_types, extension_types
        )
        azure_combined = build_table(
            "Azure", sources["Azure"], field_types, extension_types
        )

        validate_source_preservation("AWS", sources["AWS"], aws_output)
        validate_source_preservation("Azure", sources["Azure"], azure_output)

        combined = pa.concat_tables([aws_combined, azure_combined])
        if not (
            aws_output.schema.equals(azure_output.schema, check_metadata=True)
            and aws_output.schema.equals(combined.schema, check_metadata=True)
        ):
            raise ValueError("AWS, Azure, and combined output schemas differ.")

        report_focus_gaps(combined)

        output_paths = (AWS_OUTPUT, AZURE_OUTPUT, COMBINED_OUTPUT)
        existing_outputs = [str(path) for path in output_paths if path.exists()]
        if existing_outputs:
            raise FileExistsError(
                "Refusing to overwrite existing normalized output(s): "
                + ", ".join(existing_outputs)
            )

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        pq.write_table(aws_output, AWS_OUTPUT)
        pq.write_table(azure_output, AZURE_OUTPUT)
        pq.write_table(combined, COMBINED_OUTPUT)

        print(f"Wrote: {AWS_OUTPUT}")
        print(f"Wrote: {AZURE_OUTPUT}")
        print(f"Wrote: {COMBINED_OUTPUT}")
        print(
            "RESULT: Outputs written; this does not establish FOCUS 1.5 compliance."
        )
        return 0
    except (FileNotFoundError, TypeError, ValueError, OSError, pa.ArrowException) as error:
        print(f"Normalization failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
