import pandas as pd

df = pd.read_csv("data/processed/orders_cleaned.csv")

# Convert timestamp
df["created_at_ist"] = pd.to_datetime(df["created_at_ist"])

# Filter since launch
launch_date = pd.Timestamp("2026-09-28")

df = df[df["created_at_ist"] >= launch_date].copy()

# Remove test orders
df = df[df["is_test"] == False].copy()

# Keep delivered orders only
df = df[df["status"] == "DELIVERED"].copy()

# Count night and day orders
night_orders = (df["time_category"] == "Night").sum()
day_orders = (df["time_category"] == "Day").sum()

total_orders = night_orders + day_orders

# Calculate percentage
night_share = (night_orders / total_orders) * 100

print("Night Orders:", night_orders)
print("Day Orders:", day_orders)
print("Total Orders:", total_orders)

print("\nNight Order Share:", round(night_share, 2), "%")