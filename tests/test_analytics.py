from datetime import date
from decimal import Decimal
from unittest.mock import Mock

from openai import APIConnectionError
import pandas as pd

from app.charts import build_chart
from app.config import Config
from app.insights import generate_insight


def test_chart_accepts_pandas_string_labels_and_decimal_amounts():
    frame = pd.DataFrame({
        "category": pd.Series(["books", "games"], dtype="string"),
        "revenue": [Decimal("12.30"), Decimal("7.00")],
    })
    chart = build_chart(frame)
    assert chart.data[0].type == "bar"
    assert list(chart.data[0].x) == ["books", "games"]


def test_line_uses_typed_dates_and_sorts_them():
    frame = pd.DataFrame({
        "period": [date(2018, 2, 1), date(2018, 1, 1), None],
        "orders": [5, 2, 10],
    })
    chart = build_chart(frame)
    assert chart.data[0].type == "scatter"
    assert list(chart.data[0].y) == [2, 5]


def test_chart_skips_ambiguous_and_empty_shapes():
    assert build_chart(pd.DataFrame()) is None
    assert build_chart(pd.DataFrame({"label": ["a", "a"], "value": [3, 4]})) is None
    assert build_chart(pd.DataFrame({"label": ["a", "b"], "x": [1, 2], "y": [3, 4]})) is None
    assert build_chart(pd.DataFrame({"x": [1, 2], "y": [3, 4]})) is None


def test_summary_empty_and_api_fallback(monkeypatch):
    monkeypatch.setattr(Config, "OPENAI_API_KEY", "test-only")
    client = Mock()
    client.chat.completions.create.side_effect = APIConnectionError(request=Mock())
    monkeypatch.setattr("app.insights.openai_client", lambda: client)
    assert generate_insight("question", pd.DataFrame(), False) == "The query returned no rows."
    client.chat.completions.create.assert_not_called()
    summary = generate_insight("question", pd.DataFrame({"orders": [5]}), True)
    assert "row limit" in summary
    assert "orders: 5" in summary
