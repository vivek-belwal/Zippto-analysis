
import pandas as pd

# Orders dataset load
df = pd.read_csv("data/raw/orders.csv")

# Total records
print("Total Orders:", len(df))

# Duplicate orders
print("\nDuplicate Orders:")
print(df["order_id"].duplicated().sum())

# Missing values
print("\nMissing Values:")
print(df.isnull().sum())

# City names
print("\nCities:")
print(df["city"].value_counts())

# Order status
print("\nOrder Status:")
print(df["status"].value_counts())

# Test orders
print("\nTest Orders:")
print(df["is_test"].value_counts())

# Date format sample
print("\nCreated At Sample:")
print(df["created_at"].head())
