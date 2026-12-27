import pandas as pd

df = pd.read_csv("data/processed/orders_cleaned.csv")

print("All Orders:")
print(df["status"].value_counts())

print("\nTest and Non-Test Orders:")
print(df["is_test"].value_counts())

# Remove test orders
df = df[df["is_test"] == False].copy()

# Keep only delivered orders
delivered = df[df["status"] == "DELIVERED"].copy()

print("\nFinal Delivered Orders:", len(delivered))

print("\nDelivered Night Orders:",
      len(delivered[delivered["time_category"] == "Night"]))

print("\nDelivered Day Orders:",
      len(delivered[delivered["time_category"] == "Day"]))