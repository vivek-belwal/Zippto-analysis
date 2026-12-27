import pandas as pd

df = pd.read_csv("data/processed/orders_cleaned.csv")

print("Timestamp samples:")
print(df["created_at"].sample(10).to_string(index=False))

print("\nSource system counts:")
print(df["source_system"].value_counts())

print("\nTimestamp format counts:")
print("UTC timestamps:", df["created_at"].str.contains("Z", na=False).sum())
print("Without Z:", (~df["created_at"].str.contains("Z", na=False)).sum())