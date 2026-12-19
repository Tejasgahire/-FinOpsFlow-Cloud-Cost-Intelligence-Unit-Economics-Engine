import pandas as pd

# Load datasets
aws = pd.read_csv("AWS_original.csv")
azure = pd.read_csv("Azure_original.csv")

# Dataset shape
print("AWS Shape:", aws.shape)
print("Azure Shape:", azure.shape)

#  Dataset information
print("\nAWS Information")
aws.info()

print("\nAzure Information")
azure.info()



#  Missing values
print("\nAWS Missing Values")
print(aws.isnull().sum())

print("\nAzure Missing Values")
print(azure.isnull().sum())

# Duplicate records
print("\nAWS Duplicates:", aws.duplicated().sum())
print("Azure Duplicates:", azure.duplicated().sum())

#  Statistical summary : Understand cost and usage distributions
print("\nAWS Statistical Summary")
print(aws.describe(include="all").T)

print("\nAzure Statistical Summary")

print(azure.describe(include="all").T)



#  Unique values in each column
print("\nAWS Unique Values")

print(aws.nunique())


print("\nAzure Unique Values")

print(azure.nunique())


#  Column names
print("\nAWS Columns:", aws.columns.tolist())

print("\nAzure Columns:", azure.columns.tolist())
