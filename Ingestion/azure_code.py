
import pandas as pd
import numpy as np

np.random.seed(42)

n = 1500

azure = pd.DataFrame({
    "BillingAccountId": np.random.choice(
        ["BA1001", "BA1002", "BA1003"], n),
    "SubscriptionId": np.random.choice(
        ["SUB101", "SUB102", "SUB103"], n),
    "ResourceGroup": np.random.choice(
        ["Production", "Development",
         "Testing", "Analytics"], n),
    "ResourceLocation": np.random.choice(
        ["East US", "West US", "Central India",
         "Europe"], n),
    "ProductName": np.random.choice(
        ["Virtual Machines", "Blob Storage",
         "SQL Database", "Azure Functions"], n),
    "MeterCategory": np.random.choice(
        ["Compute", "Storage", "Database",
         "Networking"], n),
    "MeterName": np.random.choice(
        ["D2s v3", "Hot LRS", "SQL S0",
         "Bandwidth"], n),
    "Date": pd.date_range(
        "2026-01-01", periods=n, freq="h"),
    "Quantity": np.round(
        np.random.uniform(1, 500, n), 2),
    "UnitOfMeasure": np.random.choice(
        ["Hours", "GB", "Requests"], n),
    "Currency": "USD",
    "CostInBillingCurrency": np.round(
        np.random.uniform(1, 250, n), 2)
})

azure.to_csv("azure_data.csv", index=False)

print("Shape:", azure.shape)
print(azure.head())