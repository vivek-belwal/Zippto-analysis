import pandas as pd
from pathlib import Path

df = pd.read_csv("data/processed/orders_cleaned.csv")

# Remove test orders
df = df[df["is_test"] == False].copy()

# Keep only delivered orders
delivered = df[df["status"] == "DELIVERED"].copy()

# Create processed folder if needed
Path("data/processed").mkdir(exist_ok=True)

# Save delivered dataset
delivered.to_csv(
    "data/processed/delivered_orders.csv",
    index=False
)

print("Delivered dataset created successfully!")
print("Total delivered orders:", len(delivered))
print("Total columns:", len(delivered.columns))