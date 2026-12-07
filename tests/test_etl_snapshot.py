from decimal import Decimal

import pandas as pd
import pytest

from etl.extract import SOURCE_COLUMNS, extract_all
from etl.report import build_quality_report
from etl.transform import transform
from etl.validate import DataValidationError, validate


@pytest.fixture
def source_files(tmp_path):
    rows = {
        "customers": {"customer_id": "0001", "customer_unique_id": "person", "customer_city": "NA"},
        "orders": {
            "order_id": "order", "customer_id": "0001", "order_status": "delivered",
            "order_purchase_timestamp": "2018-01-01 10:00:00",
        },
        "order_items": {
            "order_id": "order", "order_item_id": "1", "product_id": "product",
            "seller_id": "seller", "price": "10.20", "freight_value": "2.05",
        },
        "order_payments": {
            "order_id": "order", "payment_sequential": "1", "payment_type": "credit_card",
            "payment_value": "12.25",
        },
        "order_reviews": {"review_id": "review", "order_id": "order", "review_score": "4"},
        "products": {"product_id": "product"},
        "sellers": {"seller_id": "seller"},
        "category_translation": {
            "product_category_name": "livros", "product_category_name_english": "books",
        },
    }
    files = {table: f"{table}.csv" for table in rows}
    for table, row in rows.items():
        pd.DataFrame([row], columns=SOURCE_COLUMNS[table]).to_csv(
            tmp_path / files[table], index=False,
        )
    return tmp_path, files


def test_snapshot_preserves_ids_money_and_optional_values(source_files):
    raw = extract_all(*source_files)
    cleaned = transform(raw)
    validate(cleaned)

    assert cleaned["customers"].loc[0, "customer_id"] == "0001"
    assert cleaned["customers"].loc[0, "customer_city"] == "NA"
    assert cleaned["order_items"].loc[0, "price"] == Decimal("10.20")
    assert pd.isna(cleaned["orders"].loc[0, "order_delivered_customer_date"])
    assert cleaned["orders"].loc[0, "order_purchase_timestamp"] == pd.Timestamp("2018-01-01 10:00:00")


def test_missing_file(source_files):
    folder, files = source_files
    (folder / files["customers"]).unlink()

    with pytest.raises(FileNotFoundError, match="customers"):
        extract_all(*source_files)


@pytest.mark.parametrize(
    ("csv", "message"),
    [
        ("customer_id\n001\n", "invalid columns"),
        (",".join(SOURCE_COLUMNS["customers"]) + "\n", "no data rows"),
        (
            ",".join(SOURCE_COLUMNS["customers"]) + "\nexcess,001,person,12345,city,SP\n",
            "more fields than the header",
        ),
        ("", "is empty"),
    ],
)
def test_incomplete_source_files_are_rejected(source_files, csv, message):
    folder, files = source_files
    (folder / files["customers"]).write_text(csv)

    with pytest.raises(ValueError, match=message):
        extract_all(*source_files)


def test_identical_rows_are_counted_and_removed(source_files):
    raw = extract_all(*source_files)
    raw["order_items"] = pd.concat([raw["order_items"]] * 2, ignore_index=True)

    cleaned = transform(raw)
    validate(cleaned)
    report = build_quality_report(raw, cleaned)
    assert report["rows_removed_by_cleaning"]["order_items"] == 1
    assert report["cleaned_row_counts"]["order_items"] == 1


def test_conflicting_composite_key_is_rejected(source_files):
    raw = extract_all(*source_files)
    conflicting = raw["order_items"].assign(price="42.00")
    raw["order_items"] = pd.concat([raw["order_items"], conflicting], ignore_index=True)

    with pytest.raises(DataValidationError, match="conflicting rows for key order_id, order_item_id"):
        validate(transform(raw))


@pytest.mark.parametrize(
    ("table", "column", "value", "message"),
    [
        ("orders", "order_purchase_timestamp", "bad-date", "invalid values"),
        ("orders", "order_estimated_delivery_date", "2017-02-30 00:00:00", "invalid values"),
        ("orders", "order_purchase_timestamp", "", "missing required"),
        ("orders", "customer_id", "unknown", "no match in customers"),
        ("order_items", "order_item_id", "1.5", "invalid values"),
        ("order_items", "price", "-1", "below 0"),
        ("order_items", "price", "12.345", "invalid values"),
        ("order_payments", "payment_value", "", "missing required"),
        ("order_reviews", "review_score", "6", "between 1 and 5"),
        ("products", "product_weight_g", "inf", "invalid values"),
    ],
)
def test_invalid_rows_fail(source_files, table, column, value, message):
    raw = extract_all(*source_files)
    raw[table].loc[0, column] = value

    with pytest.raises(DataValidationError, match=message):
        validate(transform(raw))
