{{ config(materialized='table') }}

with aws as (
    select
        source_provider_dataset as cloud_provider,
        source_row_number,
        BilledCost,
        BillingCurrency,

        x_aws_provider_name,
        x_aws_service_name,
        x_aws_billing_period_start,
        x_aws_charge_period_start,
        cast(null as date) as azure_source_date,

        x_aws_service_category,
        x_aws_region_name,
        x_aws_resource_id,
        x_aws_charge_category,
        x_aws_consumed_quantity,
        x_aws_consumed_unit,
        x_aws_billed_cost,
        x_aws_billing_currency,

        cast(null as varchar) as x_azure_subscription_id,
        cast(null as varchar) as x_azure_resource_group,
        cast(null as varchar) as x_azure_resource_location,
        cast(null as varchar) as x_azure_product_name,
        cast(null as varchar) as x_azure_meter_category,
        cast(null as varchar) as x_azure_meter_name,
        cast(null as double) as x_azure_quantity,
        cast(null as varchar) as x_azure_unit_of_measure,
        cast(null as decimal(17,15)) as x_azure_cost_in_billing_currency,
        cast(null as varchar) as x_azure_billing_currency_code,
        cast(null as varchar) as x_azure_charge_type
    from {{ ref('stg_finops_aws') }}
),

azure as (
    select
        source_provider_dataset as cloud_provider,
        source_row_number,
        BilledCost,
        BillingCurrency,

        cast(null as varchar) as x_aws_provider_name,
        cast(null as varchar) as x_aws_service_name,
        cast(null as timestamp) as x_aws_billing_period_start,
        cast(null as timestamp) as x_aws_charge_period_start,
        azure_source_date,

        cast(null as varchar) as x_aws_service_category,
        cast(null as varchar) as x_aws_region_name,
        cast(null as varchar) as x_aws_resource_id,
        cast(null as varchar) as x_aws_charge_category,
        cast(null as double) as x_aws_consumed_quantity,
        cast(null as varchar) as x_aws_consumed_unit,
        cast(null as decimal(11,10)) as x_aws_billed_cost,
        cast(null as varchar) as x_aws_billing_currency,

        x_azure_subscription_id,
        x_azure_resource_group,
        x_azure_resource_location,
        x_azure_product_name,
        x_azure_meter_category,
        x_azure_meter_name,
        x_azure_quantity,
        x_azure_unit_of_measure,
        x_azure_cost_in_billing_currency,
        x_azure_billing_currency_code,
        x_azure_charge_type
    from {{ ref('stg_finops_azure') }}
)

select
    cloud_provider,
    source_row_number,
    BilledCost,
    BillingCurrency,
    x_aws_provider_name,
    x_aws_service_name,
    x_aws_billing_period_start,
    x_aws_charge_period_start,
    azure_source_date,
    x_aws_service_category,
    x_aws_region_name,
    x_aws_resource_id,
    x_aws_charge_category,
    x_aws_consumed_quantity,
    x_aws_consumed_unit,
    x_aws_billed_cost,
    x_aws_billing_currency,
    x_azure_subscription_id,
    x_azure_resource_group,
    x_azure_resource_location,
    x_azure_product_name,
    x_azure_meter_category,
    x_azure_meter_name,
    x_azure_quantity,
    x_azure_unit_of_measure,
    x_azure_cost_in_billing_currency,
    x_azure_billing_currency_code,
    x_azure_charge_type
from aws

union all

select
    cloud_provider,
    source_row_number,
    BilledCost,
    BillingCurrency,
    x_aws_provider_name,
    x_aws_service_name,
    x_aws_billing_period_start,
    x_aws_charge_period_start,
    azure_source_date,
    x_aws_service_category,
    x_aws_region_name,
    x_aws_resource_id,
    x_aws_charge_category,
    x_aws_consumed_quantity,
    x_aws_consumed_unit,
    x_aws_billed_cost,
    x_aws_billing_currency,
    x_azure_subscription_id,
    x_azure_resource_group,
    x_azure_resource_location,
    x_azure_product_name,
    x_azure_meter_category,
    x_azure_meter_name,
    x_azure_quantity,
    x_azure_unit_of_measure,
    x_azure_cost_in_billing_currency,
    x_azure_billing_currency_code,
    x_azure_charge_type
from azure
