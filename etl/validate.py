import pandas as pd


class DataValidationError(ValueError):
    """Raised when source data fails the snapshot contract."""


KEY_COLUMNS = {
    "customers": ("customer_id",),
    "orders": ("order_id",),
    "order_items": ("order_id", "order_item_id"),
    "order_payments": ("order_id", "payment_sequential"),
    "order_reviews": ("review_id", "order_id"),
    "products": ("product_id",),
    "sellers": ("seller_id",),
    "category_translation": ("product_category_name",),
}

REQUIRED_VALUES = {
    "customers": ("customer_unique_id",),
    "orders": ("customer_id", "order_status", "order_purchase_timestamp"),
    "order_items": ("product_id", "seller_id", "price", "freight_value"),
    "order_payments": ("payment_type", "payment_value"),
    "category_translation": ("product_category_name_english",),
}

FOREIGN_KEYS = (
    ("orders", "customer_id", "customers"),
    ("order_items", "order_id", "orders"),
    ("order_items", "product_id", "products"),
    ("order_items", "seller_id", "sellers"),
    ("order_payments", "order_id", "orders"),
    ("order_reviews", "order_id", "orders"),
)

MINIMUMS = {
    "order_items": {"order_item_id": 1, "price": 0, "freight_value": 0},
    "order_payments": {"payment_sequential": 1, "payment_installments": 0, "payment_value": 0},
}

ORDER_STATUSES = (
    "approved", "canceled", "created", "delivered", "invoiced", "processing", "shipped", "unavailable",
)


def validate(cleaned: dict[str, pd.DataFrame]) -> None:
    for table, key in KEY_COLUMNS.items():
        frame = cleaned[table]
        if frame.empty:
            raise DataValidationError(f"{table}: cleaned source contains no rows.")

        for column in (*key, *REQUIRED_VALUES.get(table, ())):
            count = int(frame[column].isna().sum())
            if count:
                raise DataValidationError(f"{table}.{column}: {count} missing required values.")

        count = int(frame.duplicated(subset=list(key), keep=False).sum())
        if count:
            raise DataValidationError(f"{table}: {count} conflicting rows for key {', '.join(key)}.")

    for child, column, parent in FOREIGN_KEYS:
        count = int((~cleaned[child][column].isin(cleaned[parent][KEY_COLUMNS[parent][0]])).sum())
        if count:
            raise DataValidationError(f"{child}.{column}: {count} rows have no match in {parent}.")

    for table, columns in MINIMUMS.items():
        for column, minimum in columns.items():
            count = int(cleaned[table][column].dropna().lt(minimum).sum())
            if count:
                raise DataValidationError(f"{table}.{column}: {count} values are below {minimum}.")

    scores = cleaned["order_reviews"]["review_score"].dropna()
    if not scores.between(1, 5).all():
        raise DataValidationError("order_reviews.review_score: scores must be between 1 and 5.")

    if not cleaned["orders"]["order_status"].isin(ORDER_STATUSES).all():
        raise DataValidationError("orders.order_status: unrecognized source order status.")
