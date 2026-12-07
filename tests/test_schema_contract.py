from app.evaluation import EXAMPLES
from app.prompt_builder import build_sql_generation_prompt
from app.schema import SCHEMA_TABLES
from app.validator import validate_sql


def test_generation_prompt_contains_all_supported_marts():
    prompt = build_sql_generation_prompt()
    for table in SCHEMA_TABLES:
        assert f"public.{table}(" in prompt


def test_reference_queries_are_accepted_by_application():
    for example in EXAMPLES:
        assert validate_sql(example.reference_sql)
