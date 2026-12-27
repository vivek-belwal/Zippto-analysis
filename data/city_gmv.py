import pandas as pd

df = pd.read_csv("data/processed/orders_cleaned.csv")

# Convert timestamp
df["created_at_ist"] = pd.to_datetime(df["created_at_ist"])

# Launch date filter
launch_date = pd.Timestamp("2026-09-28")

df = df[df["created_at_ist"] >= launch_date].copy()

# Remove test orders
df = df[df["is_test"] == False].copy()

# Keep delivered and refunded records
df = df[df["status"].isin(["DELIVERED", "REFUNDED"])].copy()

# Calculate net GMV by city
city_gmv = (
    df.groupby("city")["gmv"]
    .sum()
    .sort_values(ascending=False)
)

print("Net GMV by City Since Launch:")
print(city_gmv)

print("\nTotal Net GMV:")
print(city_gmv.sum())