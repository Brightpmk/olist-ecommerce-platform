import logging
import os
from pathlib import Path
import subprocess
import sysconfig

from prefect import flow, task
from sqlalchemy import create_engine, text
import yaml

from app.config import Config
from etl.extract import extract_all
from etl.load import load_to_postgres
from etl.report import build_quality_report, save_quality_report
from etl.transform import transform
from etl.validate import validate


ROOT = Path(__file__).resolve().parent
logger = logging.getLogger(__name__)
REFRESH_LOCK = 782091


@task
def prepare_snapshot(raw_dir: Path, tables: dict[str, str], report_path: Path) -> dict:
    raw = extract_all(raw_dir, tables)
    cleaned = transform(raw)
    validate(cleaned)
    save_quality_report(build_quality_report(raw, cleaned), report_path)
    return cleaned


@task(retries=2, retry_delay_seconds=5)
def load_snapshot(cleaned: dict) -> None:
    load_to_postgres(Config.warehouse_url(), cleaned)


@task
def build_marts() -> None:
    dbt_dir = ROOT / "dbt"
    dbt = Path(sysconfig.get_path("scripts")) / ("dbt.exe" if os.name == "nt" else "dbt")
    command = [
        str(dbt), "build",
        "--project-dir", str(dbt_dir), "--profiles-dir", str(dbt_dir),
    ]
    dbt_env = {
        **os.environ,
        "DB_HOST": Config.DB_HOST,
        "DB_PORT": Config.DB_PORT,
        "DB_NAME": Config.DB_NAME,
    }
    subprocess.run(command, env=dbt_env, check=True)


@flow(name="Olist snapshot and analytics marts", log_prints=True)
def olist_etl_flow() -> None:
    with (ROOT / "config/config.yaml").open(encoding="utf-8") as file:
        config = yaml.safe_load(file)

    paths = config["paths"]
    cleaned = prepare_snapshot(ROOT / paths["raw_dir"], config["tables"], ROOT / paths["quality_report_path"])
    engine = create_engine(Config.warehouse_url(), hide_parameters=True)
    try:
        # Hold a session lock across source commit and dbt, including during retries.
        with engine.connect() as connection:
            acquired = connection.scalar(text("SELECT pg_try_advisory_lock(:key)"), {"key": REFRESH_LOCK})
            connection.commit()
            if not acquired:
                raise RuntimeError("Another warehouse refresh is running.")

            load_snapshot(cleaned)
            try:
                build_marts()
            except Exception as exc:
                connection.execute(text(
                    "UPDATE public.warehouse_refresh SET state = 'failed', updated_at = now()"
                ))
                connection.commit()
                logger.error("Mart build failed after the source snapshot was committed.")
                raise RuntimeError("Source snapshot committed. dbt build failed. Rerun the flow.") from exc

            connection.execute(text(
                "UPDATE public.warehouse_refresh SET state = 'ready', updated_at = now()"
            ))
            connection.commit()
    finally:
        engine.dispose()


if __name__ == "__main__":
    olist_etl_flow()
