
import pandas as pd

df = pd.read_csv("data/raw/orders.csv")

# 1. Duplicate order IDs inspect karo
duplicates = df[df.duplicated("order_id", keep=False)]

print("Total duplicate rows:", len(duplicates))

print("\nDuplicate examples:")
print(
    duplicates.sort_values("order_id")
    .head(10)
    .to_string(index=False)
)

# 2. Missing delivery time by status
print("\nMissing delivery minutes by status:")

print(
    df.groupby("status")["delivered_minutes"]
    .apply(lambda x: x.isnull().sum())
)

# 3. Check date formatspython data/inspect_issues.py
print("\nTimestamp examples:")
print(df["created_at"].sample(10).to_string(index=False))

# 4. Check city names
print("\nUnique cities:")
print(sorted(df["city"].dropna().unique()))
