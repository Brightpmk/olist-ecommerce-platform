from datetime import date, datetime
from math import isfinite

import pandas as pd
import plotly.express as px


def build_chart(frame: pd.DataFrame):
    if len(frame.columns) != 2 or not frame.columns.is_unique:
        return None

    data = frame.dropna().copy()
    if len(data) < 2:
        return None

    measures = [
        column for column in data
        if pd.api.types.infer_dtype(data[column]) in {"decimal", "integer", "floating", "mixed-integer-float"}
    ]
    if len(measures) != 1:
        return None

    y = measures[0]
    x = next(column for column in data if column != y)
    if not data[x].is_unique:
        return None
    data[y] = pd.to_numeric(data[y])
    if not data[y].map(isfinite).all():
        return None

    if all(isinstance(value, (date, datetime)) for value in data[x]):
        data[x] = pd.to_datetime(data[x], errors="coerce")
        if data[x].isna().any():
            return None
        return px.line(data.sort_values(x), x=x, y=y, title=f"{y} by {x}")
    if len(data) <= 30 and all(isinstance(value, str) for value in data[x]):
        return px.bar(data, x=x, y=y, title=f"{y} by {x}")
    return None
