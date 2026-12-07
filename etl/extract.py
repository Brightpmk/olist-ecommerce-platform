from pathlib import Path

import pandas as pd


SOURCE_COLUMNS = {
    "customers": (
        "customer_id", "customer_unique_id", "customer_zip_code_prefix",
        "customer_city", "customer_state",
    ),
    "orders": (
        "order_id", "customer_id", "order_status", "order_purchase_timestamp",
        "order_approved_at", "order_delivered_carrier_date",
        "order_delivered_customer_date", "order_estimated_delivery_date",
    ),
    "order_items": (
        "order_id", "order_item_id", "product_id", "seller_id",
        "shipping_limit_date", "price", "freight_value",
    ),
    "order_payments": (
        "order_id", "payment_sequential", "payment_type",
        "payment_installments", "payment_value",
    ),
    "order_reviews": (
        "review_id", "order_id", "review_score", "review_comment_title",
        "review_comment_message", "review_creation_date", "review_answer_timestamp",
    ),
    "products": (
        "product_id", "product_category_name", "product_name_lenght",
        "product_description_lenght", "product_photos_qty", "product_weight_g",
        "product_length_cm", "product_height_cm", "product_width_cm",
    ),
    "sellers": ("seller_id", "seller_zip_code_prefix", "seller_city", "seller_state"),
    "category_translation": ("product_category_name", "product_category_name_english"),
}


def extract_all(raw_dir: str | Path, tables: dict[str, str]) -> dict[str, pd.DataFrame]:
    if tables.keys() != SOURCE_COLUMNS.keys():
        missing = sorted(SOURCE_COLUMNS.keys() - tables.keys())
        unexpected = sorted(tables.keys() - SOURCE_COLUMNS.keys())
        raise ValueError(f"Invalid source mapping. Missing: {missing}. Unexpected: {unexpected}.")

    frames = {}
    for table, columns in SOURCE_COLUMNS.items():
        path = Path(raw_dir) / tables[table]
        if not path.is_file():
            raise FileNotFoundError(f"Missing source CSV for {table}: {path}")
        if path.stat().st_size == 0:
            raise ValueError(f"Source CSV for {table} is empty: {path}")

        try:
            # Preserve IDs and literal strings such as "NA" before typed cleaning.
            frame = pd.read_csv(path, dtype="string", keep_default_na=False, na_values=[""])
        except (ValueError, OSError) as exc:
            raise ValueError(f"Cannot read source CSV for {table}: {path}") from exc

        missing = sorted(set(columns) - set(frame.columns))
        unexpected = sorted(set(frame.columns) - set(columns))
        if missing or unexpected:
            raise ValueError(f"{table}: invalid columns. Missing: {missing}. Unexpected: {unexpected}.")
        if not isinstance(frame.index, pd.RangeIndex):
            raise ValueError(f"{table}: source CSV rows have more fields than the header.")
        if frame.empty:
            raise ValueError(f"{table}: source CSV contains no data rows.")
        frames[table] = frame.loc[:, list(columns)]

    return frames
