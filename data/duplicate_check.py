
import pandas as pd

df = pd.read_csv("data/raw/orders.csv")

# Duplicate order IDs find karo
duplicates = df[df.duplicated("order_id", keep=False)]

# Important columns compare karo
columns = [
    "customer_id",
    "store_id",
    "rider_id",
    "gmv",
    "discount",
    "delivery_fee",
    "status",
    "is_test"
]

# Check karo ki duplicate IDs mein details different hain ya nahi
for order_id, group in duplicates.groupby("order_id"):

    if len(group[columns].drop_duplicates()) > 1:
        print("Different records found:", order_id)
        print(group.to_string(index=False))

print("\nDuplicate verification completed!")
