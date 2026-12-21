import pandas as pd
import os

# Dataset file paths
AWS_PATH = "AWS_original.csv"
AZURE_PATH = "Azure_original.csv"


# 1. Load AWS dataset
def load_aws_data():
    if not os.path.exists(AWS_PATH):
        raise FileNotFoundError(f"AWS file not found: {AWS_PATH}")

    aws_data = pd.read_csv(AWS_PATH)

    print("AWS dataset loaded successfully!")
    print("AWS Shape:", aws_data.shape)

    return aws_data


# 2. Load Azure dataset
def load_azure_data():
    if not os.path.exists(AZURE_PATH):
        raise FileNotFoundError(f"Azure file not found: {AZURE_PATH}")

    azure_data = pd.read_csv(AZURE_PATH)

    print("Azure dataset loaded successfully!")
    print("Azure Shape:", azure_data.shape)

    return azure_data


# 3. Validate datasets
def validate_dataset(df, dataset_name):

    print(f"\n--- {dataset_name} DATA VALIDATION ---")

    # Check rows and columns
    print("Shape:", df.shape)

    # Check missing values
    print("\nMissing Values:")
    print(df.isnull().sum())

    # Check duplicate records
    print("\nDuplicate Records:", df.duplicated().sum())

    # Check column names
    print("\nColumns:")
    print(df.columns.tolist())

    # Check data types
    print("\nData Types:")
    print(df.dtypes)

    print(f"\n{dataset_name} validation completed!")


# 4. Main execution
if __name__ == "__main__":

    aws = load_aws_data()
    azure = load_azure_data()

    validate_dataset(aws, "AWS")
    validate_dataset(azure, "AZURE")

    print("\nBoth datasets loaded and validated successfully!")
