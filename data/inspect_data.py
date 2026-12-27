
import pandas as pd
from pathlib import Path

# Dataset folder ka location
folder = Path("data/raw")

# CSV files find karna
files = list(folder.glob("*.csv"))

# Har CSV file ko read karna
for file in files:

    print("\n==============================")
    print("FILE NAME:", file.name)

    df = pd.read_csv(file)

    # Total rows and columns
    print("Shape:", df.shape)

    # Column names
    print("Columns:", list(df.columns))

    # First 5 rows
    print("\nFirst 5 Records:")
    print(df.head())
