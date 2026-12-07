import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

from db.init_db import init_db


# Parent relations precede child relations for inserts.
SOURCE_TABLES = {
    "customers": "customers",
    "products": "products",
    "sellers": "sellers",
    "category_translation": "product_category_translation",
    "orders": "orders",
    "order_items": "order_items",
    "order_payments": "order_payments",
    "order_reviews": "order_reviews",
}


def load_to_postgres(database_url: str | URL, cleaned: dict[str, pd.DataFrame]) -> None:
    engine = create_engine(database_url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            init_db(connection)
            relations = ", ".join(f"public.{table}" for table in SOURCE_TABLES.values())
            # Truncate the FK graph together. PostgreSQL rolls it back if any insert fails.
            connection.execute(text(f"TRUNCATE TABLE {relations}"))

            for key, table in SOURCE_TABLES.items():
                cleaned[key].to_sql(
                    table, connection, schema="public", if_exists="append",
                    index=False, chunksize=5_000,
                )
            connection.execute(text(
                "UPDATE public.warehouse_refresh SET state = 'building', updated_at = now()"
            ))
    finally:
        engine.dispose()
