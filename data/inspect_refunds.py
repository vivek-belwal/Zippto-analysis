import pandas as pd

df = pd.read_csv("data/processed/orders_cleaned.csv")

print("Status-wise GMV:")
print(df.groupby("status")["gmv"].agg(["count", "sum", "min", "max"]))

print("\nNegative GMV rows:")
print((df["gmv"] < 0).sum())

print("\nRefunded order samples:")
print(
    df[df["status"] == "REFUNDED"][
        ["order_id", "status", "gmv", "discount", "delivery_fee"]
    ].head(10).to_string(index=False)
)