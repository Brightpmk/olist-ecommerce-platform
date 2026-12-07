import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import URL


load_dotenv(Path(__file__).resolve().parent.parent / ".env")


class Config:
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4o-mini")
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_NAME = os.getenv("DB_NAME", "ai_analytics_ecommerce")

    @classmethod
    def warehouse_url(cls) -> URL:
        return cls._database_url("olist_warehouse", "WAREHOUSE_DB_PASSWORD")

    @classmethod
    def analytics_url(cls) -> URL:
        return cls._database_url("olist_analytics", "ANALYTICS_DB_PASSWORD")

    @classmethod
    def _database_url(cls, user: str, password_variable: str) -> URL:
        password = os.getenv(password_variable)
        if not password:
            raise ValueError(f"Set {password_variable} before connecting to PostgreSQL.")
        return URL.create(
            "postgresql+psycopg2",
            username=user,
            password=password,
            host=cls.DB_HOST,
            port=int(cls.DB_PORT),
            database=cls.DB_NAME,
        )
