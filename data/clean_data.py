
import pandas as pd
from pathlib import Path

# Original dataset load
df = pd.read_csv("data/raw/orders.csv")

print("Original rows:", len(df))

# Duplicate order IDs remove
df_clean = df.drop_duplicates(
    subset=["order_id"],
    keep="first"
).copy()

print("Rows after removing duplicates:", len(df_clean))

print("Removed rows:", len(df) - len(df_clean))

# Processed folder create
Path("data/processed").mkdir(parents=True, exist_ok=True)

# Clean data save
df_clean.to_csv(
    "data/processed/orders_cleaned.csv",
    index=False
)

print("\nCleaned dataset saved successfully!")
