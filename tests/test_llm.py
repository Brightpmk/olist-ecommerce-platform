from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.llm import generate_sql


@pytest.mark.parametrize(("content", "expected"), [
    ('{"sql": "SELECT order_id FROM fact_orders"}', "SELECT order_id FROM fact_orders"),
    ('{"sql": null}', None),
])
def test_sql_generation_response(monkeypatch, content, expected):
    client = Mock()
    client.chat.completions.create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
    )
    monkeypatch.setattr("app.llm.openai_client", lambda: client)
    assert generate_sql("Which orders?") == expected
    assert client.chat.completions.create.call_args.kwargs["messages"][1]["role"] == "user"


@pytest.mark.parametrize("content", ["text", '{"sql": []}', '{"sql": ""}', '{}', None])
def test_unusable_generation_response(monkeypatch, content):
    client = Mock()
    client.chat.completions.create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
    )
    monkeypatch.setattr("app.llm.openai_client", lambda: client)
    with pytest.raises(ValueError):
        generate_sql("Which orders?")
