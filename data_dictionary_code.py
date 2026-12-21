import pandas as pd

# Load datasets
aws = pd.read_csv("AWS_original.csv")
azure = pd.read_csv("Azure_original.csv")

# Function to generate dictionary
def create_dictionary(df, dataset_name):

    dictionary = pd.DataFrame({
        "Column Name": df.columns,
        "Data Type": df.dtypes.astype(str).values,
        "Missing Values": df.isnull().sum().values,
        "Unique Values": df.nunique().values,
        "Sample Value": [
            df[col].dropna().iloc[0]
            if not df[col].dropna().empty else "No data"
            for col in df.columns
        ]
    })

    dictionary.insert(0, "Dataset", dataset_name)

    return dictionary

# Generate dictionaries
aws_dict = create_dictionary(aws, "AWS")
azure_dict = create_dictionary(azure, "Azure")

# Combine both dictionaries
final_dictionary = pd.concat(
    [aws_dict, azure_dict],
    ignore_index=True
)

# Save as Excel
final_dictionary.to_excel(
    "data_dictionary.xlsx",
    index=False
)

print("Data Dictionary created successfully!")
print(final_dictionary)
