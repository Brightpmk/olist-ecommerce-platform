import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine

from app.config import Config
from app.validator import validate_sql


MAX_ROWS = 1000
STATEMENT_TIMEOUT_MS = 5000
_engine: Engine | None = None


class WarehouseNotReady(RuntimeError):
    """The latest warehouse refresh is incomplete."""


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = create_engine(Config.analytics_url(), pool_pre_ping=True, hide_parameters=True)
    return _engine


def warehouse_status(connection: Connection) -> str:
    return connection.scalar(text("SELECT state FROM public.warehouse_refresh")) or "waiting"


def open_read_snapshot(connection: Connection) -> None:
    connection.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
    connection.execute(text("SET LOCAL search_path TO pg_catalog, public"))
    if warehouse_status(connection) != "ready":
        raise WarehouseNotReady("The warehouse is waiting for a successful refresh.")


def run_select_query(
    sql: str, max_rows: int = MAX_ROWS, statement_timeout_ms: int = STATEMENT_TIMEOUT_MS,
) -> tuple[pd.DataFrame, bool]:
    query = validate_sql(sql)
    if not 1 <= max_rows <= MAX_ROWS or not 1 <= statement_timeout_ms <= STATEMENT_TIMEOUT_MS:
        raise ValueError("Query limits are outside the allowed range.")

    with get_engine().begin() as connection:
        open_read_snapshot(connection)
        connection.execute(
            text("SELECT pg_catalog.set_config('statement_timeout', :timeout, true)"),
            {"timeout": f"{statement_timeout_ms}ms"},
        )
        # psycopg2 treats % as a placeholder marker when parameters are supplied.
        escaped_query = query.replace("%", "%%")
        result = connection.exec_driver_sql(
            f"SELECT * FROM ({escaped_query}) AS analytics_result LIMIT %s",
            (max_rows + 1,),
        )
        columns = list(result.keys())
        if len(set(columns)) != len(columns):
            raise ValueError("Query returned duplicate column names.")
        rows = result.fetchall()
        return pd.DataFrame.from_records(rows[:max_rows], columns=columns), len(rows) > max_rows
