
from pathlib import Path

import pandas as pd
import pytest

from src import data_cleaning


@pytest.fixture
def test_environment(tmp_path, monkeypatch):
    """Create isolated directories and synthetic Olist source files."""

    raw_dir = tmp_path / "raw"
    processed_dir = tmp_path / "processed"
    reports_dir = tmp_path / "reports"

    raw_dir.mkdir()
    processed_dir.mkdir()
    reports_dir.mkdir()

    monkeypatch.setattr(data_cleaning, "RAW_DIR", raw_dir)
    monkeypatch.setattr(data_cleaning, "PROCESSED_DIR", processed_dir)
    monkeypatch.setattr(data_cleaning, "REPORTS_DIR", reports_dir)

    datasets = {
        "customers": pd.DataFrame({
            "customer_id": ["c1", "c2", "c3", "c1", None],
            "customer_unique_id": ["u1", "u2", "u3", "u1", "u4"],
        }),

        "geolocation": pd.DataFrame({
            "geolocation_zip_code_prefix": [1000, 1000, 2000],
            "geolocation_lat": [-23.5, -23.5, -22.9],
            "geolocation_lng": [-46.6, -46.6, -43.2],
            "geolocation_city": ["city_a", "city_a", "city_b"],
            "geolocation_state": ["SP", "SP", "RJ"],
        }),

        "order_items": pd.DataFrame({
            "order_id": ["o1", "o2", "o3", "missing_order"],
            "order_item_id": [1, 1, 1, 1],
            "product_id": ["p1", "p2", "missing_product", "p1"],
            "seller_id": ["s1", "s1", "s1", "missing_seller"],
            "shipping_limit_date": [
                "2018-01-02",
                "2018-01-02",
                "2018-01-02",
                "2018-01-02",
            ],
            "price": [100, 200, 150, 50],
            "freight_value": [10, 20, 15, 5],
        }),

        "payments": pd.DataFrame({
            "order_id": ["o1", "o2", "missing_order"],
            "payment_sequential": [1, 1, 1],
            "payment_type": ["credit_card", "boleto", "credit_card"],
            "payment_installments": [1, 1, 2],
            "payment_value": [110, 220, 55],
        }),

        "reviews": pd.DataFrame({
            "review_id": ["r1", "r2"],
            "order_id": ["o1", "missing_order"],
            "review_score": [5, 2],
            "review_creation_date": ["2018-01-06", "2018-01-06"],
            "review_answer_timestamp": ["2018-01-07", "2018-01-07"],
        }),

        "orders": pd.DataFrame({
            "order_id": ["o1", "o2", "o3"],
            "customer_id": ["c1", "c2", "missing_customer"],
            "order_status": ["delivered", "delivered", "canceled"],
            "order_purchase_timestamp": [
                "2018-01-01",
                "2018-01-01",
                "2018-01-01",
            ],
            "order_approved_at": [
                "2018-01-01",
                "not-a-date",
                "2018-01-01",
            ],
            "order_delivered_carrier_date": [
                "2018-01-02",
                "2018-01-02",
                None,
            ],
            "order_delivered_customer_date": [
                "2018-01-05",
                "2018-01-02",
                None,
            ],
            "order_estimated_delivery_date": [
                "2018-01-03",
                "2018-01-03",
                "2018-01-05",
            ],
        }),

        "products": pd.DataFrame({
            "product_id": ["p1", "p2"],
            "product_category_name": ["category_a", None],
            "product_name_lenght": [10, 12],
            "product_description_lenght": [100, 120],
        }),

        "sellers": pd.DataFrame({
            "seller_id": ["s1"],
        }),

        "category_translation": pd.DataFrame({
            "product_category_name": ["category_a"],
            "product_category_name_english": ["Category A"],
        }),
    }

    filenames = {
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

    for name, df in datasets.items():
        df.to_csv(raw_dir / filenames[name], index=False)

    return raw_dir, processed_dir, reports_dir


def test_cleaning_pipeline_outputs(test_environment):
    """Verify the pipeline creates cleaned datasets and reports."""

    raw_dir, processed_dir, reports_dir = test_environment

    data_cleaning.main()

    expected_datasets = [
        "customers",
        "geolocation",
        "order_items",
        "payments",
        "reviews",
        "orders",
        "products",
        "sellers",
        "category_translation",
    ]

    expected_reports = [
        "data_quality_report.csv",
        "date_parse_report.csv",
        "key_validation_report.csv",
        "referential_integrity_report.csv",
        "order_status_distribution.csv",
    ]

    for name in expected_datasets:
        assert (processed_dir / f"{name}_clean.csv").exists()

    for name in expected_reports:
        assert (reports_dir / name).exists()


def test_geolocation_duplicates_removed(test_environment):
    """Verify exact duplicate geolocation rows are removed."""

    _, processed_dir, _ = test_environment

    data_cleaning.main()

    cleaned = pd.read_csv(processed_dir / "geolocation_clean.csv")

    assert len(cleaned) == 2


def test_product_categories_and_column_names(test_environment):
    """Verify missing categories and misspelled columns are handled."""

    _, processed_dir, _ = test_environment

    data_cleaning.main()

    products = pd.read_csv(processed_dir / "products_clean.csv")

    assert "product_name_length" in products.columns
    assert "product_description_length" in products.columns
    assert "product_name_lenght" not in products.columns

    assert products.loc[0, "product_category_name_english"] == "Category A"
    assert products.loc[1, "product_category_name"] == "unknown"
    assert products.loc[1, "product_category_name_english"] == "Unknown"


def test_delivery_metrics(test_environment):
    """Verify delivery durations, delays, and late classifications."""

    _, processed_dir, _ = test_environment

    data_cleaning.main()

    orders = pd.read_csv(processed_dir / "orders_clean.csv")

    late_order = orders.loc[orders["order_id"] == "o1"].iloc[0]
    on_time_order = orders.loc[orders["order_id"] == "o2"].iloc[0]
    canceled_order = orders.loc[orders["order_id"] == "o3"].iloc[0]

    assert late_order["actual_delivery_days"] == 4
    assert late_order["delivery_delay_days"] == 2
    assert bool(late_order["delivered_late"]) is True

    assert on_time_order["actual_delivery_days"] == 1
    assert on_time_order["delivery_delay_days"] == -1
    assert bool(on_time_order["delivered_late"]) is False

    assert pd.isna(canceled_order["actual_delivery_days"])
    assert pd.isna(canceled_order["delivery_delay_days"])
    assert pd.isna(canceled_order["delivered_late"])


def test_invalid_dates_are_reported(test_environment):
    """Verify malformed dates are counted in the date parsing report."""

    _, _, reports_dir = test_environment

    data_cleaning.main()

    report = pd.read_csv(reports_dir / "date_parse_report.csv")

    failures = report.loc[
        (report["dataset"] == "orders")
        & (report["column"] == "order_approved_at")
    ]

    assert len(failures) == 1
    assert failures.iloc[0]["parse_failures"] == 1


def test_primary_key_validation(test_environment):
    """Verify duplicate and null primary keys are identified."""

    _, _, reports_dir = test_environment

    data_cleaning.main()

    report = pd.read_csv(reports_dir / "key_validation_report.csv")

    customer_key = report.loc[
    (report["dataset"] == "customers")
    & (report["key_columns"] == "customer_id")
].iloc[0]
    assert customer_key["rows_with_duplicate_key"] == 2
    assert customer_key["rows_with_null_key"] == 1


def test_referential_integrity(test_environment):
    """Verify orphan records are identified."""

    _, _, reports_dir = test_environment

    data_cleaning.main()

    report = pd.read_csv(
        reports_dir / "referential_integrity_report.csv"
    )

    assert report["orphan_rows"].sum() >= 4


def test_missing_source_file_raises_error(test_environment):
    """Verify missing raw files cause an informative error."""

    raw_dir, _, _ = test_environment

    (raw_dir / "olist_customers_dataset.csv").unlink()

    with pytest.raises(FileNotFoundError):
        data_cleaning.main()


def test_duplicate_translation_keys_raise_error(
    test_environment,
):
    """Verify duplicate translation keys are rejected."""

    raw_dir, _, _ = test_environment

    translation_path = (
        raw_dir / "product_category_name_translation.csv"
    )

    duplicate_translation = pd.DataFrame({
        "product_category_name": [
            "category_a",
            "category_a",
        ],
        "product_category_name_english": [
            "Category A",
            "Another Category A",
        ],
    })

    duplicate_translation.to_csv(
        translation_path,
        index=False,
    )

    with pytest.raises(
        (ValueError, pd.errors.MergeError)
    ):
        data_cleaning.main()
