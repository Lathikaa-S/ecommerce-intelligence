from pathlib import Path
import pandas as pd

# Find the project folder from this script's location.
project_folder = Path(__file__).resolve().parent.parent
file_path = project_folder / "data" / "raw" / "olist_orders_dataset.csv"

# Read the CSV into a DataFrame—a table in Python.
orders = pd.read_csv(file_path)

print("FIRST 5 ORDERS:")
print(orders.head())

print("\nROWS AND COLUMNS:")
print(orders.shape)

print("\nCOLUMN NAMES:")
print(orders.columns.tolist())

# Count empty cells in each column without changing the original data.
print("\nMISSING VALUES PER COLUMN:")
print(orders.isna().sum())

# Each order should have its own order ID.
print("\nDUPLICATE ORDER IDs:")
print(orders["order_id"].duplicated().sum())

# Count orders in each status, including missing statuses if present.
print("\nORDER STATUS COUNTS:")
print(orders["order_status"].value_counts(dropna=False))
