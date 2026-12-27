
import pandas as pd

# Cleaned dataset load
df = pd.read_csv("data/processed/orders_cleaned.csv")

print("Before cleaning:")
print(df["city"].value_counts())

# City names standardize
city_mapping = {
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "gurgaon": "Gurugram",
    "gurugram": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

df["city"] = (
    df["city"]
    .str.strip()
    .str.lower()
    .map(city_mapping)
)

print("\nAfter cleaning:")
print(df["city"].value_counts())

# Save updated dataset
df.to_csv(
    "data/processed/orders_cleaned.csv",
    index=False
)

print("\nCity names standardized successfully!")
