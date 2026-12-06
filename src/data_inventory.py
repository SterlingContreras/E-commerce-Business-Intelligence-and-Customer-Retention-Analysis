
from pathlib import Path
import pandas as pd
import numpy as np

# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA = PROJECT_ROOT / "data" / "raw"
REPORTS = PROJECT_ROOT / "reports"

REPORTS.mkdir(exist_ok=True)

# Dataset inventory
inventory = []
missing_data = []

print("=" * 65)
print("OLIST E-COMMERCE DATA INVENTORY")
print("=" * 65)

csv_files = sorted(RAW_DATA.glob("*.csv"))

if not csv_files:
    raise FileNotFoundError(
        f"No CSV files found in {RAW_DATA}"
    )

for file in csv_files:
    print(f"\nInspecting: {file.name}")

    try:
        df = pd.read_csv(file, encoding="utf-8-sig", low_memory=False)
    except UnicodeDecodeError:
        df = pd.read_csv(file, encoding="latin1", low_memory=False)

    rows, columns = df.shape

    print(f"Rows: {rows:,}")
    print(f"Columns: {columns}")
    print(f"Duplicate rows: {df.duplicated().sum():,}")

    # Dataset-level inventory
    inventory.append({
        "dataset": file.name,
        "rows": rows,
        "columns": columns,
        "duplicate_rows": int(df.duplicated().sum()),
        "memory_mb": round(
            df.memory_usage(deep=True).sum() / (1024 ** 2), 2
        )
    })

    # Column-level missing value analysis
    for column in df.columns:
        missing_count = int(df[column].isna().sum())

        missing_data.append({
            "dataset": file.name,
            "column": column,
            "data_type": str(df[column].dtype),
            "missing_count": missing_count,
            "missing_percentage": round(
                (missing_count / rows) * 100, 2
            ) if rows else 0
        })

    print("\nColumn data types:")
    print(df.dtypes.to_string())

# Export reports
inventory_df = pd.DataFrame(inventory)
missing_df = pd.DataFrame(missing_data)

inventory_df.to_csv(
    REPORTS / "dataset_inventory.csv", index=False
)

missing_df.to_csv(
    REPORTS / "missing_values_report.csv", index=False
)

# Display summary
print("\n" + "=" * 65)
print("DATASET INVENTORY SUMMARY")
print("=" * 65)

print(inventory_df.to_string(index=False))

print("\nTotal records across datasets:")
print(f"{inventory_df['rows'].sum():,}")

print("\nReports saved to:", REPORTS)
print("Data inventory completed successfully.")
