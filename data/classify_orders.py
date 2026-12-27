import pandas as pd

df = pd.read_csv("data/processed/orders_cleaned.csv")

# Convert timestamp column
df["created_at_ist"] = pd.to_datetime(df["created_at_ist"])

# Extract hour
df["order_hour"] = df["created_at_ist"].dt.hour

# Classify orders
df["time_category"] = df["order_hour"].apply(
    lambda hour: "Night" if 0 <= hour < 4 else "Day"
)

print("Night and Day Orders:")
print(df["time_category"].value_counts())

print("\nHourly Order Distribution:")
print(df["order_hour"].value_counts().sort_index())

# Save
df.to_csv("data/processed/orders_cleaned.csv", index=False)

print("\nNight and Day classification completed!")