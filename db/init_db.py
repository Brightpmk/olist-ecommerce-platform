from pathlib import Path

from sqlalchemy.engine import Connection


def init_db(connection: Connection) -> None:
    """Ensure source tables exist using the loader's transaction."""
    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
    connection.exec_driver_sql(schema)
