import json

from openai import OpenAI

from app.config import Config
from app.prompt_builder import build_sql_generation_prompt


def openai_client() -> OpenAI:
    if not Config.OPENAI_API_KEY:
        raise ValueError("Set OPENAI_API_KEY to use the analytics assistant.")
    return OpenAI(api_key=Config.OPENAI_API_KEY, timeout=20, max_retries=0)


def generate_sql(question: str) -> str | None:
    response = openai_client().chat.completions.create(
        model=Config.MODEL_NAME,
        messages=[
            {"role": "system", "content": build_sql_generation_prompt()},
            {"role": "user", "content": question},
        ],
        response_format={"type": "json_object"},
        temperature=0,
        max_completion_tokens=1000,
    )
    content = response.choices[0].message.content if response.choices else None
    if not content:
        raise ValueError("SQL generation returned no response.")
    payload = json.loads(content)
    if not isinstance(payload, dict) or set(payload) != {"sql"}:
        raise ValueError("SQL generation returned an invalid response.")
    query = payload["sql"]
    if query is not None and (not isinstance(query, str) or not query.strip()):
        raise ValueError("SQL generation returned an invalid query.")
    return query
