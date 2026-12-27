import pandas as pd

df = pd.read_csv("data/processed/orders_cleaned.csv")

# UTC timestamps ko IST mein convert karo
utc_mask = df["created_at"].str.endswith("Z")

df["created_at_ist"] = pd.NaT

df.loc[utc_mask, "created_at_ist"] = (
    pd.to_datetime(df.loc[utc_mask, "created_at"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
    .dt.tz_localize(None)
)

# App timestamps already IST hain
df.loc[~utc_mask, "created_at_ist"] = pd.to_datetime(
    df.loc[~utc_mask, "created_at"]
)

print("Original timestamps:")
print(df["created_at"].head(10))

print("\nConverted IST timestamps:")
print(df["created_at_ist"].head(10))

print("\nMissing converted timestamps:")
print(df["created_at_ist"].isna().sum())

# Save updated dataset
df.to_csv("data/processed/orders_cleaned.csv", index=False)

print("\nIST timestamps saved successfully!")