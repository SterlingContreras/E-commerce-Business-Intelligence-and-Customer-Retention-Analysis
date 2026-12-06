from pathlib import Path
import pandas as pd
import numpy as np

# ------------------------------------------------------------
# Olist E-Commerce Analytics: reproducible data-cleaning pipeline
# ------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

FILES = {
    "customers": "olist_customers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

DATE_COLUMNS = {
    "orders": [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ],
    "order_items": ["shipping_limit_date"],
    "reviews": ["review_creation_date", "review_answer_timestamp"],
}

# Primary keys expected to be unique in these source tables.
PRIMARY_KEYS = {
    "customers": ["customer_id"],
    "orders": ["order_id"],
    "products": ["product_id"],
    "sellers": ["seller_id"],
    "category_translation": ["product_category_name"],
}


def read_csv_safely(path):
    """Read a CSV while accommodating a possible legacy encoding."""
    try:
        return pd.read_csv(path, encoding="utf-8-sig", low_memory=False)
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding="latin1", low_memory=False)


def add_quality_record(records, dataset, input_rows, output_rows,
                       exact_duplicates_removed, df):
    records.append({
        "dataset": dataset,
        "input_rows": int(input_rows),
        "output_rows": int(output_rows),
        "exact_duplicates_removed": int(exact_duplicates_removed),
        "missing_cells_after_cleaning": int(df.isna().sum().sum()),
        "duplicate_rows_after_cleaning": int(df.duplicated().sum()),
    })


def main():
    print("=" * 70)
    print("OLIST DATA CLEANING PIPELINE")
    print("=" * 70)

    missing_files = [
        filename for filename in FILES.values()
        if not (RAW_DIR / filename).exists()
    ]
    if missing_files:
        raise FileNotFoundError(
            "The following expected files are missing from data/raw:\n"
            + "\n".join(missing_files)
        )

    data = {}
    quality_records = []
    date_parse_records = []

    # 1. Load source datasets and remove exact duplicate rows only.
    for name, filename in FILES.items():
        path = RAW_DIR / filename
        df = read_csv_safely(path)
        input_rows = len(df)

        # Exact duplicate removal is appropriate for the geolocation
        # source because it contains repeated identical rows. For the
        # other tables, preserve rows and report duplicates for review.
        duplicates_removed = 0
        if name == "geolocation":
            duplicates_removed = int(df.duplicated().sum())
            df = df.drop_duplicates().copy()

        data[name] = df

        print(
            f"Loaded {filename}: {input_rows:,} rows "
            f"({duplicates_removed:,} exact duplicates removed)"
        )

    # 2. Parse dates explicitly. Invalid non-null values become NaT and
    # are counted in the quality report rather than silently ignored.
    for dataset, columns in DATE_COLUMNS.items():
        df = data[dataset]
        for column in columns:
            original_non_null = int(df[column].notna().sum())
            parsed = pd.to_datetime(df[column], errors="coerce")
            parse_failures = int(parsed.isna().sum()) - int(df[column].isna().sum())

            date_parse_records.append({
                "dataset": dataset,
                "column": column,
                "original_non_null_values": original_non_null,
                "parse_failures": max(parse_failures, 0),
            })
            df[column] = parsed

    # 3. Correct misspelled source column names in the products table.
    products = data["products"].rename(columns={
        "product_name_lenght": "product_name_length",
        "product_description_lenght": "product_description_length",
    }).copy()

    # 4. Preserve missing product categories as an explicit category.
    # Do not invent physical dimensions or product descriptions.
    products["product_category_name"] = (
        products["product_category_name"].fillna("unknown")
    )

    translations = data["category_translation"].copy()
    if translations["product_category_name"].duplicated().any():
        raise ValueError(
            "Category translation contains duplicate source category keys."
        )

    products = products.merge(
        translations,
        on="product_category_name",
        how="left",
        validate="many_to_one",
    )
    products["product_category_name_english"] = (
        products["product_category_name_english"]
        .fillna("Unknown")
    )
    data["products"] = products

    # 5. Add derived delivery metrics. These are populated only when the
    # required dates exist; no missing delivery dates are imputed.
    orders = data["orders"].copy()
    delivered = orders["order_status"].eq("delivered")

    orders["actual_delivery_days"] = (
        orders["order_delivered_customer_date"]
        - orders["order_purchase_timestamp"]
    ).dt.total_seconds() / 86400

    orders["estimated_delivery_days"] = (
        orders["order_estimated_delivery_date"]
        - orders["order_purchase_timestamp"]
    ).dt.total_seconds() / 86400

    orders["delivery_delay_days"] = (
        orders["order_delivered_customer_date"]
        - orders["order_estimated_delivery_date"]
    ).dt.total_seconds() / 86400

    # True means delivered after the estimated date. Missing dates remain null.
    orders["delivered_late"] = pd.Series(
        pd.NA, index=orders.index, dtype="boolean"
    )
    comparable_dates = (
        delivered
        & orders["order_delivered_customer_date"].notna()
        & orders["order_estimated_delivery_date"].notna()
    )
    orders.loc[comparable_dates, "delivered_late"] = (
        orders.loc[comparable_dates, "delivery_delay_days"] > 0
    )
    data["orders"] = orders

    # 6. Validate expected primary keys. Do not silently drop key duplicates.
    key_check_records = []
    for dataset, keys in PRIMARY_KEYS.items():
        df = data[dataset]
        duplicate_key_rows = int(df.duplicated(subset=keys, keep=False).sum())
        null_key_rows = int(df[keys].isna().any(axis=1).sum())

        key_check_records.append({
            "dataset": dataset,
            "key_columns": ", ".join(keys),
            "rows_with_duplicate_key": duplicate_key_rows,
            "rows_with_null_key": null_key_rows,
        })

    # 7. Referential integrity checks. These are reported, not used to
    # delete source records automatically.
    reference_checks = [
        ("orders.customer_id -> customers.customer_id",
         "orders", "customer_id", "customers", "customer_id"),
        ("order_items.order_id -> orders.order_id",
         "order_items", "order_id", "orders", "order_id"),
        ("order_items.product_id -> products.product_id",
         "order_items", "product_id", "products", "product_id"),
        ("order_items.seller_id -> sellers.seller_id",
         "order_items", "seller_id", "sellers", "seller_id"),
        ("payments.order_id -> orders.order_id",
         "payments", "order_id", "orders", "order_id"),
        ("reviews.order_id -> orders.order_id",
         "reviews", "order_id", "orders", "order_id"),
    ]

    reference_records = []
    for label, child_name, child_col, parent_name, parent_col in reference_checks:
        child = data[child_name]
        parent_values = set(data[parent_name][parent_col].dropna().unique())
        orphan_mask = (
            child[child_col].notna()
            & ~child[child_col].isin(parent_values)
        )
        reference_records.append({
            "relationship": label,
            "orphan_rows": int(orphan_mask.sum()),
        })

    # 8. Export processed datasets and a quality report.
    for name, df in data.items():
        output_path = PROCESSED_DIR / f"{name}_clean.csv"
        df.to_csv(output_path, index=False)
        print(f"Saved {output_path.name}: {len(df):,} rows")

    # Record the actual row changes from source to processed datasets.
    # The only intentional row removal in this pipeline is exact
    # duplicate removal from geolocation.
    for name, df in data.items():
        source_path = RAW_DIR / FILES[name]
        source_df = read_csv_safely(source_path)
        removed = (
            int(source_df.duplicated().sum())
            if name == "geolocation" else 0
        )
        add_quality_record(
            quality_records,
            name,
            len(source_df),
            len(df),
            removed,
            df,
        )

    pd.DataFrame(quality_records).to_csv(
        REPORTS_DIR / "data_quality_report.csv", index=False
    )
    pd.DataFrame(date_parse_records).to_csv(
        REPORTS_DIR / "date_parse_report.csv", index=False
    )
    pd.DataFrame(key_check_records).to_csv(
        REPORTS_DIR / "key_validation_report.csv", index=False
    )
    pd.DataFrame(reference_records).to_csv(
        REPORTS_DIR / "referential_integrity_report.csv", index=False
    )

    data["orders"]["order_status"].value_counts(dropna=False).rename_axis(
        "order_status"
    ).reset_index(name="order_count").to_csv(
        REPORTS_DIR / "order_status_distribution.csv", index=False
    )

    print("\n" + "=" * 70)
    print("CLEANING SUMMARY")
    print("=" * 70)
    print(pd.DataFrame(quality_records).to_string(index=False))

    print("\nKey validation:")
    print(pd.DataFrame(key_check_records).to_string(index=False))

    print("\nReferential integrity:")
    print(pd.DataFrame(reference_records).to_string(index=False))

    print("\nReports saved to:", REPORTS_DIR)
    print("Processed datasets saved to:", PROCESSED_DIR)
    print("\nPipeline completed.")


if __name__ == "__main__":
    main()
