# FOCUS Mapping Review

Status: **REVIEW DRAFT - NOT A FINAL APPROVED SCHEMA**

This document reviews the AWS and Azure billing exports before FOCUS normalization. It is a mapping proposal only. No normalization code or schema approval is represented here.

The FOCUS requirements in this review refer to the official [FOCUS Specification 1.5](https://focus.finops.org/docs/specification/v1-5/) and its Cost and Usage dataset column requirements.

## Sources Reviewed

- `AWS_original.csv`
- `Azure_original.csv`
- `data_dictionary.xlsx`
- `data/processed/aws_cleaned.parquet`
- `data/processed/azure_cleaned.parquet`
- `data_cleaning.py`
- `data_validation.py`

The data dictionary describes 12 AWS source columns and 12 Azure source columns. The cleaned Parquet files retain those source columns and add a one-based `source_row_number`.

## Mapping Status Definitions

- **DIRECT**: The source value can populate the FOCUS field without value transformation, except for required type conversion or null normalization.
- **CONTROLLED**: The source value is semantically close, but its value set or provider convention must be mapped to an approved FOCUS controlled vocabulary.
- **UNAVAILABLE**: There is no source column that can populate the FOCUS field safely.
- **PROVIDER-SPECIFIC**: The source column should be retained as provider metadata or a FOCUS extension field rather than mapped to the proposed FOCUS field.
- **PENDING TEAM CONFIRMATION**: The mapping is uncertain and must not be implemented until confirmed.

## FOCUS 1.5 Field Requirement Levels

FOCUS Cost and Usage columns are identified as:

- **Mandatory**: The column must be present for a Cost and Usage dataset. The 1.5 specification also defines whether each mandatory column allows null values and has value constraints.
- **Conditional**: The column is required when the specified operating-model condition applies.
- **Recommended**: The specification identifies the column as recommended but does not make it mandatory for every Cost and Usage dataset.

This document does not treat provider-specific source coverage or a close semantic name as FOCUS compliance. A dataset that omits mandatory FOCUS 1.5 columns or supplies values that have not been derived according to approved rules must not be called fully FOCUS 1.5 compliant.

## AWS Source-to-FOCUS Mapping

| AWS source column | Data dictionary type | Proposed FOCUS field | Classification | Null/type handling | Review decision |
|---|---|---|---|---|---|
| `ProviderName` | string | `ServiceProviderName` | DIRECT SOURCE-PROVENANCE | String; preserve original provider value; whitespace-only is null | In FOCUS 1.5, the output column is `ServiceProviderName`; the AWS source column `ProviderName` is provider-specific source data. Preserve it as the AWS source field and map it only through an approved source-provenance rule. |
| `BillingPeriodStart` | string/timestamp source | `BillingPeriodStart` | DIRECT | Timestamp, format `YYYY-MM-DD HH:MM:SS`, timezone not currently declared | Convert to timestamp only after confirming timezone semantics. |
| `ChargePeriodStart` | string/timestamp source | `ChargePeriodStart` | DIRECT | Timestamp, format `YYYY-MM-DD HH:MM:SS`, timezone not currently declared | Convert to timestamp; no timezone or end timestamp is invented. |
| `ServiceName` | string | `ServiceName` | DIRECT | Nullable string; preserve original text exactly before normalization | Direct semantic mapping. |
| `ServiceCategory` | string | `ServiceCategory` | CONTROLLED / PENDING TEAM CONFIRMATION | Nullable string | Mandatory FOCUS 1.5 column. Its value must use an approved FOCUS 1.5 allowed service-category value. AWS `ServiceCategory` is not assumed to already comply, and provider labels must not be renamed or inferred without an approved mapping table. |
| `RegionName` | string | `RegionName` | DIRECT | Nullable string; 5 missing values in the dictionary | Preserve source text in the FOCUS region field until canonical region IDs/names are approved. |
| `ResourceId` | string | `ResourceId` | DIRECT | Nullable string; 133 missing values in the dictionary | Preserve exact identifier without trimming internal characters or inventing a resource. |
| `ChargeCategory` | string | `ChargeCategory` | CONTROLLED | Nullable string | Map provider values such as `Usage` to the FOCUS controlled value only after confirmation. |
| `ConsumedQuantity` | float64 | `ConsumedQuantity` | DIRECT | Nullable decimal/float-compatible number; 2 missing values | Normalize as a numeric value without rounding; preserve `null` when missing. |
| `ConsumedUnit` | string | `ConsumedUnit` | DIRECT | Nullable string; 2 missing values | Preserve the provider unit text exactly; unit normalization is pending. |
| `BilledCost` | float64 source | `BilledCost` | DIRECT | Decimal in cleaned Parquet; exact finite value; null if source is missing | Use Decimal/Arrow decimal; never use floating-point arithmetic. |
| `BillingCurrency` | string | `BillingCurrency` | CONTROLLED | String; values must match a confirmed currency-code convention | `USD` may be retained if it is a valid FOCUS currency code; no currency conversion or defaulting. |

## Azure Source-to-FOCUS Mapping

| Azure source column | Data dictionary type | Proposed FOCUS field | Classification | Null/type handling | Review decision |
|---|---|---|---|---|---|
| `SubscriptionId` | string | `SubAccountId` | CONTROLLED / PENDING TEAM CONFIRMATION | Nullable string; preserve exact identifier | Azure subscription identity is semantically close to FOCUS sub-account identity, but confirm whether FOCUS `SubAccountId` is the approved target. |
| `ResourceGroup` | string | `SubAccountName` or provider extension | PENDING TEAM CONFIRMATION | Nullable string; preserve original value | Do not assume resource-group is a FOCUS sub-account name. Prefer provider extension until confirmed. |
| `ResourceLocation` | string | `RegionName` | CONTROLLED | Nullable string | Preserve Azure location text; do not convert to a canonical region name or region ID without a confirmed mapping. |
| `Date` | string/calendar date | `ChargePeriodStart` | PENDING TEAM CONFIRMATION | Calendar date `MM/DD/YYYY` source; cleaned date32 with no time or timezone | Azure `Date` cannot directly populate FOCUS `ChargePeriodStart` until its business meaning and the FOCUS Date/Time timezone convention are confirmed. Do not add midnight or a timezone, derive an end time, or infer that this date is a charge-period boundary. |
| `ProductName` | string | `ServiceName` | PENDING TEAM CONFIRMATION | Nullable string | Product and FOCUS service are related but not guaranteed equivalent. Confirm the mapping. |
| `MeterCategory` | string | `ServiceCategory` | PENDING TEAM CONFIRMATION | Nullable string | Mandatory FOCUS 1.5 column. Azure `MeterCategory` may describe a provider service or meter grouping, not a FOCUS service category. It must not be copied directly; confirm an approved mapping to the FOCUS 1.5 allowed service-category values. |
| `MeterName` | string | `SkuName` or provider extension | PENDING TEAM CONFIRMATION | Nullable string | Meter name may be an SKU/meter label, but this should not be inferred until confirmed. |
| `Quantity` | float64 | `ConsumedQuantity` | DIRECT | Nullable decimal/float-compatible number | Preserve finite numeric value and nulls; no rounding or default quantity. |
| `UnitOfMeasure` | string | `ConsumedUnit` | DIRECT | Nullable string | Preserve the Azure unit text; a unit normalization table is still pending. |
| `CostInBillingCurrency` | float64 source | `BilledCost` | DIRECT | Decimal in cleaned Parquet; exact finite value | Use Decimal/Arrow decimal; do not substitute effective cost or convert currency. |
| `BillingCurrencyCode` | string | `BillingCurrency` | CONTROLLED | String | Preserve valid source code; confirm that FOCUS should receive it unchanged. |
| `ChargeType` | string | `ChargeCategory` | CONTROLLED | Nullable/string | `Usage` is a candidate for FOCUS `Usage`, but approved provider-to-controlled-value rules are required. |

## Azure and AWS Quantity Precision

The cleaned Azure `Quantity` and AWS `ConsumedQuantity` columns are currently stored as double-precision floating-point values in their Parquet schemas. FOCUS 1.5 defines `ConsumedQuantity` as a Decimal metric, so the team must assess and document whether the available source precision and decimal scale require conversion to an exact decimal representation before FOCUS normalization. Any conversion must be approved and must not rely on binary floating-point arithmetic that could introduce rounding differences.

## Unavailable FOCUS Fields

The current sources do not provide the following fields safely. They must remain null or be supplied by a future approved source, never fabricated:

- `BillingAccountId`
- `BillingAccountName`
- `BillingPeriodEnd`
- `ChargePeriodEnd`
- `EffectiveCost`
- `InvoiceIssuerName`
- `PricingQuantity`
- `PricingUnit`
- `PublisherName`
- `RegionId`
- `ResourceName`
- `SkuId`
- `SkuPriceId`
- `SubAccountId`, unless the Azure `SubscriptionId` mapping is approved
- `SubAccountName`, unless the Azure `ResourceGroup` mapping is approved

Also, the absence of a source field must not trigger inference from another semantically related field. For example, a missing resource name must not be derived from `ResourceId`, and missing effective cost must not be derived from `BilledCost`.

## Mandatory FOCUS 1.5 Cost and Usage Field Assessment

The table below records the mandatory Cost and Usage fields currently reviewed from the official FOCUS 1.5 Cost and Usage dataset requirements. It distinguishes presence in the FOCUS output from nullability and source/derivation coverage. It is not a claim that every FOCUS 1.5 requirement is already satisfied.

| FOCUS 1.5 column | Mandatory column presence | Null values permitted | AWS source coverage | Azure source coverage | Additional source or approved derivation required |
|---|---|---|---|---|---|
| `BilledCost` | Required | No | `BilledCost` can populate the field | `CostInBillingCurrency` can populate the field | Confirm exact invoiced-cost meaning and use Decimal values; no float rounding or inference |
| `BillingAccountId` | Required | No | Unavailable | Unavailable | Billing-account source or approved account-mapping rule |
| `BillingAccountName` | Required | Yes | Unavailable | Unavailable | Account-name source or approved derivation, if available and permitted |
| `BillingCurrency` | Required | No | `BillingCurrency` | `BillingCurrencyCode` | Approve controlled currency-code mapping; no currency conversion or defaulting |
| `BillingPeriodEnd` | Required | No | Unavailable; `BillingPeriodStart` does not provide the end | Unavailable | Additional billing-period-end source or approved period derivation |
| `BillingPeriodStart` | Required | No | `BillingPeriodStart` is available | Unavailable | AWS Date/Time and timezone confirmation; Azure additional source or approved period derivation |
| `ChargeCategory` | Required | No | `ChargeCategory` candidate | `ChargeType` candidate | Approved provider-to-FOCUS controlled-value mapping |
| `ChargeClass` | Required | Yes | Unavailable | Unavailable | Source or approved charge-class derivation |
| `ChargeDescription` | Required | Yes | Unavailable | Unavailable | Authoritative description source or approved derivation; service/product names alone are not sufficient |
| `ChargePeriodEnd` | Required | No | Unavailable | Unavailable | Additional charge-period-end source or approved period derivation |
| `ChargePeriodStart` | Required | No | `ChargePeriodStart` available, pending Date/Time format/timezone confirmation | `Date` is not direct evidence of the charge-period start | Approved Azure date meaning/timezone rule or additional source |
| `ContractedCost` | Required | No | Unavailable | Unavailable | Contract/contracted-price source or approved contracted-cost derivation |
| `EffectiveCost` | Required | No | Unavailable | Unavailable | Allocation/effective-cost source or approved derivation |
| `HostProviderName` | Required | Yes, only in specified cases | No source field is defined yet | No source field is defined yet | Pending provider/hosting interpretation. It may be null only when FOCUS permits it, must not be null otherwise, must match `ServiceProviderName` in all other cases, and must reflect an explicitly selected or exposed host provider when applicable |
| `InvoiceIssuerName` | Required | No | Unavailable | Unavailable | Invoice-issuer source or approved issuer identity rule |
| `ListCost` | Required | No | Unavailable | Unavailable | List-price source or approved list-cost derivation |
| `PricingQuantity` | Required | Yes | Source quantity is not automatically confirmed as pricing quantity | Source quantity is not automatically confirmed as pricing quantity | Approved pricing-quantity derivation and unit/quantity semantics |
| `PricingUnit` | Required | Yes | `ConsumedUnit` is not automatically confirmed as pricing unit | `UnitOfMeasure` is not automatically confirmed as pricing unit | Approved pricing-unit mapping or additional source |
| `ServiceCategory` | Required | No | `ServiceCategory` requires controlled-vocabulary mapping | `MeterCategory` requires controlled-vocabulary mapping | Approved mappings to FOCUS 1.5 allowed service-category values |
| `ServiceName` | Required | No | `ServiceName` | `ProductName` candidate | Confirm Azure product-to-service mapping; no silent inference |
| `ServiceProviderName` | Required | No | AWS `ProviderName` candidate, provenance pending | No Azure source field is assumed | Approved AWS/Azure provider identity or source-provenance rule |

`BilledCost` is Decimal in FOCUS 1.5 and must not be null. Both cleaned cost fields should be retained exactly and converted to an exact Decimal representation when the output is normalized; the current cleaned cost fields use Arrow decimal types, while the source quantity fields remain a separate precision concern. AWS `BillingPeriodStart` provides a candidate for the FOCUS mandatory Date/Time field, but Azure does not have a corresponding billing-period-start source. Azure `Date` must not be substituted for Azure `BillingPeriodStart`.

Conditional and recommended fields must be assessed separately against the declared FOCUS operating model. Examples include commitment-discount fields, capacity-reservation fields, availability zone, tags, charge frequency, and service subcategory. Their presence or absence is not resolved by this source review alone.

## Conditional FOCUS Fields and Operating-Model Assessment

The following fields are conditional in FOCUS 1.5 Cost and Usage. Their presence is required only when the stated operating-model condition applies. A provider source with a similar name does not by itself prove that the condition applies; the source value must also be semantically compatible and the team must approve the operating-model declaration.

### Usage Measurement

FOCUS condition: **Includes Usage Measurement**.

The datasets contain quantities and units, so usage measurement is suggested but not formally confirmed. Charge categories and SKU/price identity must be reviewed before declaring this condition.

| FOCUS field | FOCUS requirement and nullability | Does source data suggest the condition applies? | AWS source availability | Azure source availability | Mapping or data gap | Team confirmation |
|---|---|---|---|---|---|---|
| `ConsumedQuantity` | Conditional; Decimal; required when usage measurement applies and has FOCUS nullability tied to SKU price, charge category, and commitment corrections. | Possibly. AWS and Azure have quantity fields, but usage data does not alone prove the FOCUS operating-model declaration. | `ConsumedQuantity` is available and stored as double in the cleaned Parquet file. | `Quantity` is available and stored as double in the cleaned Parquet file. | Both quantities require exact Decimal assessment and confirmed mapping to metered consumption. | **PENDING TEAM CONFIRMATION** |
| `ConsumedUnit` | Conditional; String; required when usage measurement applies. | Possibly, based on AWS `ConsumedUnit` and Azure `UnitOfMeasure`, but provider unit semantics are not yet confirmed. | `ConsumedUnit` is available. | `UnitOfMeasure` is available. | Source units are provider measurement conventions, not automatically FOCUS consumed units. | **PENDING TEAM CONFIRMATION** |

### Regions

FOCUS condition: **Includes Regions**.

AWS `RegionName` and Azure `ResourceLocation` suggest regional information exists, but the operating model and FOCUS `RegionId` meaning remain unconfirmed. Source region names must not be relabeled as FOCUS region IDs.

| FOCUS field | FOCUS requirement and nullability | Does source data suggest the condition applies? | AWS source availability | Azure source availability | Mapping or data gap | Team confirmation |
|---|---|---|---|---|---|---|
| `RegionId` | Conditional; String; required when the operating model includes regions. | Inconclusive. Regional display text is present, but no region identifier is present. | No dedicated region ID; `RegionName` must not be used as an ID. | No dedicated region ID; `ResourceLocation` must not be used as an ID. | Confirmed FOCUS region IDs are unavailable. | **PENDING TEAM CONFIRMATION** |
| `RegionName` | Conditional; String; required when the operating model includes regions and must not be null when `RegionId` is populated. | Possibly. AWS has `RegionName`; Azure has `ResourceLocation`. | `RegionName` is available. | `ResourceLocation` is available as candidate source text. | AWS text can be preserved and reviewed; Azure location text needs an approved mapping. A name must not be inferred when no `RegionId` exists. | **PENDING TEAM CONFIRMATION** |

### Provisioned Resources

FOCUS condition: **Includes Provisioned Resources**.

AWS contains resource identifiers, while Azure contains resource organization/location and product information but no confirmed `ResourceId` or `ResourceName`. The presence of these provider fields does not automatically prove that all charges are related to provisioned resources.

| FOCUS field | FOCUS requirement and nullability | Does source data suggest the condition applies? | AWS source availability | Azure source availability | Mapping or data gap | Team confirmation |
|---|---|---|---|---|---|---|
| `ResourceId` | Conditional; String; required when provisioned resources apply and must be null for charges unrelated to a resource. | Inconclusive. AWS has identifiers and Azure has resource-related attributes, but resource relationship is not confirmed for every charge. | `ResourceId` is available, with 133 missing values in the dictionary. | No source `ResourceId`; `ResourceGroup` and subscription/location fields are not resource identifiers. | AWS identifier may be preserved only if it satisfies FOCUS uniqueness and resource relationship rules. Azure requires an additional source or approved mapping. | **PENDING TEAM CONFIRMATION** |
| `ResourceName` | Conditional; String; required when provisioned resources apply. | Inconclusive. No direct resource-name source is present. | No separate resource name; `ResourceId` must not be used as a name. | No resource name; product, meter, or resource-group text must not be inferred as a name. | Resource names are unavailable; an approved source or derivation is required. | **PENDING TEAM CONFIRMATION** |

### Unit Pricing

FOCUS condition: **Includes Unit Pricing**.

The current sources do not provide confirmed SKU identities, SKU meter metadata, SKU price details, or unit prices. Azure `MeterName`/`UnitOfMeasure` and AWS `ConsumedUnit` are semantically suggestive but are not evidence of FOCUS unit-pricing fields.

| FOCUS field | FOCUS requirement and nullability | Does source data suggest the condition applies? | AWS source availability | Azure source availability | Mapping or data gap | Team confirmation |
|---|---|---|---|---|---|---|
| `SkuId` | Conditional; String; required when unit pricing applies. | Not suggested by confirmed source fields. | No dedicated SKU ID. | No dedicated SKU ID; `MeterName` is not confirmed as a SKU ID. | Additional SKU or approved SKU-identity derivation is required. | **PENDING TEAM CONFIRMATION** |
| `SkuMeter` | Conditional; String; required when unit pricing applies. | Azure meter terminology is suggestive only. | No dedicated SKU meter field. | `MeterName` may describe a billing meter but is not confirmed as FOCUS `SkuMeter`. | Meter semantics and SKU relationship need approval. | **PENDING TEAM CONFIRMATION** |
| `SkuPriceDetails` | Conditional; JSON; required when unit pricing applies. | Not suggested by confirmed source fields. | Unavailable | Unavailable | Additional pricing metadata or approved JSON derivation is required. | **PENDING TEAM CONFIRMATION** |
| `SkuPriceId` | Conditional; String; required when unit pricing applies. | Not suggested by confirmed source fields. | Unavailable | Unavailable | No source SKU price identity is available. | **PENDING TEAM CONFIRMATION** |
| `ContractedUnitPrice` | Conditional; Decimal; required when unit pricing applies. | Not suggested by the available billed-cost or quantity fields. | Unavailable | Unavailable | Contracted price source or approved derivation is required. | **PENDING TEAM CONFIRMATION** |
| `ListUnitPrice` | Conditional; Decimal; required when unit pricing applies. | Not suggested by confirmed source fields. | Unavailable | Unavailable | List-price source or approved derivation is required. | **PENDING TEAM CONFIRMATION** |

### Subaccounts

FOCUS condition: **Includes Sub Accounts**.

Azure `SubscriptionId` is a candidate sub-account identifier, but this does not establish that FOCUS sub-account semantics apply. Resource groups and AWS account information are not confirmed sub-account fields.

| FOCUS field | FOCUS requirement and nullability | Does source data suggest the condition applies? | AWS source availability | Azure source availability | Mapping or data gap | Team confirmation |
|---|---|---|---|---|---|---|
| `SubAccountId` | Conditional; String; required when the operating model includes sub accounts. | Possibly for Azure, but not confirmed by the source alone. | No subscription or sub-account ID source. | `SubscriptionId` is a candidate source. | Azure subscription-to-sub-account mapping remains unresolved. | **PENDING TEAM CONFIRMATION** |
| `SubAccountName` | Conditional; String; required when the operating model includes sub accounts. | Inconclusive. Azure has resource-group text, but it is not a confirmed sub-account name. | Unavailable | `ResourceGroup` is candidate source text only. | Resource-group text must not be labeled as FOCUS sub-account name without approval. | **PENDING TEAM CONFIRMATION** |

## Provider-Specific Preservation

Every source column should remain available in the normalized dataset or be explicitly recorded in provider-specific extension columns. Proposed naming is illustrative only and is not a final schema:

- AWS: `x_aws_provider_name`, `x_aws_billing_period_start`, `x_aws_charge_period_start`, `x_aws_service_name`, `x_aws_service_category`, `x_aws_region_name`, `x_aws_resource_id`, `x_aws_charge_category`, `x_aws_consumed_quantity`, `x_aws_consumed_unit`, `x_aws_billed_cost`, and `x_aws_billing_currency`.
- Azure: `x_azure_subscription_id`, `x_azure_resource_group`, `x_azure_resource_location`, `x_azure_date`, `x_azure_product_name`, `x_azure_meter_category`, `x_azure_meter_name`, `x_azure_quantity`, `x_azure_unit_of_measure`, `x_azure_cost_in_billing_currency`, `x_azure_billing_currency_code`, and `x_azure_charge_type`.

Preservation requirements:

- Do not overwrite provider identifiers or labels with canonical names.
- Do not discard source rows, source values, or provider-specific columns.
- Preserve whitespace semantics from the source until null handling is applied; only blank/whitespace-only values become null.
- Preserve exact Decimal values in cost and quantity fields where quantity is decimal-like.
- Retain `source_row_number` for traceability to the original CSV record.

## Type and Null Handling

| FOCUS/output type | Rule |
|---|---|
| String | Blank or whitespace-only source values become null. Nonblank text is retained exactly unless an approved controlled mapping changes it. |
| Timestamp | AWS values use `YYYY-MM-DD HH:MM:SS`. Invalid, blank, timezone-ambiguous, or unsupported values require review; do not guess or add timezone values. |
| Date | Azure `Date` is a calendar date in source format `MM/DD/YYYY` and must remain date32 with no time or timezone in the cleaned/normalized representation. |
| Decimal cost | Parse from source text exactly with `Decimal`. Preserve scale and exact value; use Arrow decimal storage; reject NaN and infinity. |
| Numeric quantity | Preserve nulls and finite values. Do not silently replace invalid quantities or convert to an arbitrary precision. |
| Integer traceability | `source_row_number` must be unique and cover `1..N` for the original data row count. |

## Unresolved Mapping Decisions

The following items are **PENDING TEAM CONFIRMATION**:

1. Confirm whether Azure `SubscriptionId` should map to FOCUS `SubAccountId`.
2. Confirm whether Azure `ResourceGroup` is a sub-account name or provider-only metadata.
3. Confirm the semantic meaning of Azure `Date`: billing period date, charge period date, or another period field.
4. Confirm whether Azure `ProductName` should map to `ServiceName`.
5. Confirm whether Azure `MeterCategory` is `ServiceCategory`, and whether `MeterName` is `SkuName` or provider-only metadata.
6. Approve the exact provider-to-FOCUS mappings for `ChargeCategory`/`ChargeType`.
7. Approve controlled mappings for AWS `ServiceCategory` and Azure `MeterCategory`.
8. Approve canonical rules for AWS `RegionName` and Azure `ResourceLocation`, if region canonicalization is required.
9. Define timezone policy for AWS period timestamps.
10. Approve whether billing and charge period end fields can be left null or derived by documented FOCUS rules.
11. Approve final provider extension names and whether all original source fields must remain in the normalized output.
12. Approve the AWS source-to-`ServiceProviderName` provenance rule and whether `AWS` is the exact required FOCUS value.
13. Approve an Azure source-provenance rule for `ServiceProviderName`; no Azure source column is assumed to identify FOCUS `ServiceProviderName` until confirmed.
14. Approve exact mappings from AWS `ServiceCategory` and Azure `MeterCategory` to the FOCUS 1.5 allowed `ServiceCategory` values.
15. Approve the AWS/Azure hosting interpretation for `HostProviderName`, including allowed null circumstances and when it must match `ServiceProviderName`.
16. Declare whether the operating model includes usage measurement and approve Decimal mappings for `ConsumedQuantity` and `ConsumedUnit`.
17. Declare whether the operating model includes regions and approve FOCUS `RegionId`/`RegionName` coverage.
18. Declare whether the operating model includes provisioned resources and approve FOCUS resource IDs/names.
19. Declare whether the operating model includes unit pricing and provide or approve mappings for SKU and unit-price fields.
20. Declare whether the operating model includes sub accounts and approve Azure subscription/resource-group mappings or additional sources.

No decision above should be implemented by guessing, using a constant, or deriving a value from another field.

## Normalized-Output Validation Rules

The normalized output should be rejected or reported as failing when any of the following occurs:

1. **File and row completeness**
   - AWS and Azure output row counts equal their original CSV row counts.
   - No source row is dropped or duplicated.
   - `source_row_number` is present, unique, integer, and exactly `1..N`.

2. **Source-to-output traceability**
   - Every normalized row maps back to exactly one original source row.
   - Every source column is either mapped or preserved in an approved provider-extension field.
   - No original provider-specific value is overwritten or lost.

3. **Complete source comparison**
   - Text fields match original values unless the source blank was normalized to null or an approved mapping changed a controlled value.
   - AWS timestamps match the original `YYYY-MM-DD HH:MM:SS` value.
   - Azure `Date` is represented as the same calendar date with no time or timezone.
   - Quantity and cost values match exactly for corresponding source rows.

4. **Decimal and numeric correctness**
   - Cost fields use a decimal Arrow/Python type.
   - Cost values are finite and exact; no rounding or float conversion occurs.
   - Quantity values are finite and preserve nulls.
   - Negative quantities/costs and zero costs are detected and remain unchanged unless an approved normalization rule says otherwise.

5. **Null handling**
   - Blank and whitespace-only source values normalize to null.
   - Missing counts are preserved for unmapped source values.
   - No null is silently replaced with `0`, an empty string, provider name, date, or category.

6. **Controlled mappings**
   - Every controlled FOCUS field contains an approved FOCUS value.
   - Unapproved source values are reported rather than guessed.
   - Reversible provider-specific values remain available for audit.

7. **Unavailability rules**
   - Fields with no source column remain null unless a separate approved source is introduced.
   - The output must not infer billing/charge end dates, effective cost, resource names, or account names from unrelated fields.

8. **Data quality**
   - Duplicate source rows are detected and reported, not removed.
   - Missing source columns, missing Parquet columns, duplicate `source_row_number` values, changed/missing records, and changed text/numeric/date values are reported with source row and column context.

## FOCUS 1.5 Compliance Gaps

The current AWS/Azure datasets and cleaned Parquet files are useful source and traceability datasets, but they do not yet establish a fully FOCUS 1.5 compliant Cost and Usage output.

Before the output can be called FOCUS 1.5 compliant, the project needs:

- Additional billing-account, billing-period, charge-period-end, invoice-issuer, contracted-cost, effective-cost, list-cost, pricing-quantity, pricing-unit, charge-class, and charge-description data or an approved derivation rule supported by an authoritative source.
- AWS and Azure billing-period-start coverage must be completed. AWS `BillingPeriodStart` is available, while Azure requires an additional source or approved derivation; Azure `Date` must not be substituted.
- Approved Decimal handling for `BilledCost` and source/derivation rules for any effective, contracted, and list cost fields. Both providers have candidate billed-cost sources, but the result must satisfy FOCUS Decimal, currency, invoicing, and nullability requirements.
- An approved `HostProviderName` rule for AWS and Azure, including whether and where null is permitted and the circumstances in which the value must match `ServiceProviderName`.
- Approved timezone and Date/Time conventions for AWS and Azure period fields, plus confirmation of the meaning of Azure `Date`.
- An approved mapping for AWS `ChargeCategory` and Azure `ChargeType` to FOCUS `ChargeCategory`.
- Approved mappings from AWS `ServiceCategory` and Azure `MeterCategory` to the FOCUS 1.5 allowed `ServiceCategory` values.
- Approved AWS and Azure values or provenance rules for mandatory `ServiceProviderName`.
- Confirmation of Azure `SubscriptionId`, `ResourceGroup`, `ProductName`, `MeterName`, and other candidate mappings before use as FOCUS account, service, or SKU fields.
- Decimal-scale and precision assessment for quantity fields and exact Decimal storage for FOCUS monetary and quantity metrics.
- An operating-model declaration that identifies applicable conditional fields and the additional source data or derivations required for those fields.
- Approval of the usage-measurement, regions, provisioned-resource, unit-pricing, and sub-account operating-model conditions, including the corresponding conditional FOCUS fields.
- A complete mandatory-column presence check, controlled-vocabulary check, nullability check, data-type check, and relationship/period validation for the final normalized output.

Until these gaps are closed and reviewed, the normalized output should be described as an in-progress FOCUS-oriented mapping or FOCUS candidate dataset, not as fully FOCUS 1.5 compliant.
