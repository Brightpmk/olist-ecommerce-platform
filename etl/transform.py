from decimal import Decimal

import pandas as pd

from etl.validate import DataValidationError


DATE_COLUMNS = {
    "orders": (
        "order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
        "order_delivered_customer_date", "order_estimated_delivery_date",
    ),
    "order_items": ("shipping_limit_date",),
    "order_reviews": ("review_creation_date", "review_answer_timestamp"),
}

INTEGER_COLUMNS = {
    "customers": ("customer_zip_code_prefix",),
    "sellers": ("seller_zip_code_prefix",),
    "order_items": ("order_item_id",),
    "order_payments": ("payment_sequential", "payment_installments"),
    "order_reviews": ("review_score",),
}

AMOUNT_COLUMNS = {
    "order_items": ("price", "freight_value"),
    "order_payments": ("payment_value",),
}

PRODUCT_NUMBER_COLUMNS = (
    "product_name_lenght", "product_description_lenght", "product_photos_qty",
    "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm",
)


def _check_conversion(table: str, column: str, invalid: pd.Series, expected: str) -> None:
    count = int(invalid.sum())
    if count:
        raise DataValidationError(f"{table}.{column}: {count} invalid values. Expected {expected}.")


def transform(raw: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    cleaned = {}
    for table, source in raw.items():
        frame = source.copy()
        for column in frame.columns:
            if column not in ("review_comment_title", "review_comment_message"):
                values = frame[column].astype("string").str.strip()
                frame[column] = values.mask(values.eq(""))

        for column in DATE_COLUMNS.get(table, ()):
            raw_values = frame[column]
            parsed = pd.to_datetime(raw_values, format="%Y-%m-%d %H:%M:%S", errors="coerce")
            _check_conversion(table, column, raw_values.notna() & parsed.isna(), "a timestamp")
            frame[column] = parsed

        for column in INTEGER_COLUMNS.get(table, ()):
            raw_values = frame[column]
            parsed = pd.to_numeric(raw_values, errors="coerce")
            valid = raw_values.str.fullmatch(r"[+-]?[0-9]+", na=False) & parsed.between(
                -(2**31), 2**31 - 1
            )
            _check_conversion(table, column, raw_values.notna() & ~valid, "a 32-bit integer")
            frame[column] = parsed.astype("Int64")

        for column in AMOUNT_COLUMNS.get(table, ()):
            raw_values = frame[column]
            valid = raw_values.str.fullmatch(r"[+-]?[0-9]{1,10}(\.[0-9]{1,2})?", na=False)
            _check_conversion(table, column, raw_values.notna() & ~valid, "a NUMERIC(12,2) amount")
            frame[column] = raw_values.map(Decimal, na_action="ignore")

        if table == "products":
            for column in PRODUCT_NUMBER_COLUMNS:
                raw_values = frame[column]
                parsed = pd.to_numeric(raw_values, errors="coerce")
                invalid = parsed.isna() | parsed.isin([float("inf"), float("-inf")])
                _check_conversion(table, column, raw_values.notna() & invalid, "a finite number")
                frame[column] = parsed.astype("Float64")

        # Equal rows are safe to collapse. The validator rejects differing rows with the same key.
        cleaned[table] = frame.drop_duplicates(ignore_index=True)

    return cleaned
