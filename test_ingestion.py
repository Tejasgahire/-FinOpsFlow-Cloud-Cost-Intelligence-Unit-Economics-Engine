from data_ingestion import load_aws_data, load_azure_data

print("STARTING INGESTION TEST")

# Test AWS dataset
aws = load_aws_data()

assert not aws.empty, "AWS dataset is empty!"
assert aws.shape[1] == 12, "AWS should have 12 columns!"

print("AWS ingestion test PASSED")

# Test Azure dataset
azure = load_azure_data()

assert not azure.empty, "Azure dataset is empty!"
assert azure.shape[1] == 12, "Azure should have 12 columns!"

print("Azure ingestion test PASSED")

print("\nALL INGESTION TESTS PASSED!")
