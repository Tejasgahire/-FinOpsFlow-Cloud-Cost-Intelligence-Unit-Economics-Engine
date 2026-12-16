import pandas as pd
import numpy as np

np.random.seed(42)

n = 1500

aws = pd.DataFrame({
    "LineItemId": range(1, n + 1),
    "AccountId": np.random.choice(
        ["AWS101", "AWS102", "AWS103"], n),
    "ProductName": np.random.choice(
        ["EC2", "S3", "RDS", "Lambda", "CloudWatch"], n),
    "Region": np.random.choice(
        ["us-east-1", "us-west-2", "ap-south-1",
         "eu-west-1"], n),
    "UsageType": np.random.choice(
        ["Compute", "Storage", "Database",
         "Serverless"], n),
    "Operation": np.random.choice(
        ["RunInstances", "PutObject",
         "CreateDB", "Invoke"], n),
    "UsageStartDate": pd.date_range(
        "2026-01-01", periods=n, freq="h"),
    "UsageAmount": np.round(
        np.random.uniform(1, 500, n), 2),
    "Unit": np.random.choice(
        ["Hours", "GB", "Requests"], n),
    "RateCode": np.random.randint(1000, 9999, n),
    "Currency": "USD",
    "UnblendedCost": np.round(
        np.random.uniform(1, 250, n), 2)
})

aws.to_csv("aws_data.csv", index=False)

print("AWS dataset generated successfully!")
print("Shape:", aws.shape)
print(aws.head())