{{ config(materialized='view') }}

select
    BilledCost,
    BillingCurrency,
    source_provider_dataset,
    source_row_number,
    x_aws_provider_name,
    x_aws_billing_period_start,
    x_aws_charge_period_start,
    x_aws_service_name,
    x_aws_service_name as service_name,
    x_aws_service_category,
    x_aws_region_name,
    x_aws_resource_id,
    x_aws_charge_category,
    x_aws_consumed_quantity,
    x_aws_consumed_unit,
    x_aws_billed_cost,
    x_aws_billing_currency
from {{ source('finops', 'focus_normalized') }}
where source_provider_dataset = 'AWS'
