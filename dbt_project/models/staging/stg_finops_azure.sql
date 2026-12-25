{{ config(materialized='view') }}

select
    BilledCost,
    BillingCurrency,
    source_provider_dataset,
    source_row_number,
    x_azure_subscription_id,
    x_azure_resource_group,
    x_azure_resource_location,
    x_azure_date,
    x_azure_date as azure_source_date,
    x_azure_product_name,
    x_azure_product_name as service_product,
    x_azure_meter_category,
    x_azure_meter_name,
    x_azure_quantity,
    x_azure_unit_of_measure,
    x_azure_cost_in_billing_currency,
    x_azure_billing_currency_code,
    x_azure_charge_type
from {{ source('finops', 'focus_normalized') }}
where source_provider_dataset = 'Azure'
