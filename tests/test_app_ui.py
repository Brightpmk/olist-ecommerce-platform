from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from app.validator import InvalidQuery


APP = Path(__file__).resolve().parents[1] / "app/main.py"


@pytest.mark.parametrize(("mode", "message_type", "message"), [
    ("unsupported", "info", "cannot answer"),
    ("invalid", "error", "outside the supported analytics SQL"),
    ("empty", "info", "returned no rows"),
])
def test_request_outcomes(monkeypatch, mode, message_type, message):
    engine = MagicMock()
    monkeypatch.setattr("app.db.get_engine", lambda: engine)
    monkeypatch.setattr("app.db.warehouse_status", lambda _: "ready")
    monkeypatch.setattr("app.llm.generate_sql", lambda _: None if mode == "unsupported" else "mock SQL")

    def run_query(_):
        if mode == "invalid":
            raise InvalidQuery("private details")
        assert mode == "empty"
        return pd.DataFrame(columns=["order_id"]), False

    monkeypatch.setattr("app.db.run_select_query", run_query)
    app = AppTest.from_file(str(APP)).run()
    app.text_input[0].set_value("A business question")
    app.button[0].click().run()
    assert not app.exception
    assert message in getattr(app, message_type)[0].value
    assert not app.dataframe


def test_incomplete_warehouse_disables_question_form(monkeypatch):
    engine = MagicMock()
    monkeypatch.setattr("app.db.get_engine", lambda: engine)
    monkeypatch.setattr("app.db.warehouse_status", lambda _: "failed")
    app = AppTest.from_file(str(APP)).run()
    assert not app.exception
    assert "Warehouse status: failed" in app.warning[0].value
    assert not app.text_input
