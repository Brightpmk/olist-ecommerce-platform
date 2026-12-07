import logging
import os
from pathlib import Path
import subprocess
import sysconfig

from prefect import flow, task
import yaml

from app.config import Config
from etl.extract import extract_all
from etl.load import load_to_postgres
from etl.report import build_quality_report, save_quality_report
from etl.transform import transform
from etl.validate import validate


ROOT = Path(__file__).resolve().parent
logger = logging.getLogger(__name__)


@task
def prepare_snapshot(raw_dir: Path, tables: dict[str, str], report_path: Path) -> dict:
    raw = extract_all(raw_dir, tables)
    cleaned = transform(raw)
    validate(cleaned)
    save_quality_report(build_quality_report(raw, cleaned), report_path)
    return cleaned


@task(retries=2, retry_delay_seconds=5)
def load_snapshot(cleaned: dict) -> None:
    load_to_postgres(Config.DATABASE_URL, cleaned)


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
        "DB_USER": Config.DB_USER,
        "DB_PASSWORD": Config.DB_PASSWORD,
    }
    subprocess.run(command, env=dbt_env, check=True)


@flow(name="Olist snapshot and analytics marts", log_prints=True)
def olist_etl_flow() -> None:
    with (ROOT / "config/config.yaml").open(encoding="utf-8") as file:
        config = yaml.safe_load(file)

    paths = config["paths"]
    cleaned = prepare_snapshot(ROOT / paths["raw_dir"], config["tables"], ROOT / paths["quality_report_path"])
    load_snapshot(cleaned)
    try:
        build_marts()
    except (OSError, subprocess.CalledProcessError) as exc:
        logger.exception("Mart build failed after the source snapshot was committed.")
        raise RuntimeError("Source snapshot committed. dbt build failed. Fix dbt and rebuild the marts.") from exc


if __name__ == "__main__":
    olist_etl_flow()
