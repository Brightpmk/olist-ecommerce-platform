import pandas as pd
import pytest

from analysis.scripts import run_analysis


def test_monthly_growth_uses_consecutive_months_with_nonzero_prior_revenue(tmp_path, monkeypatch):
    monkeypatch.setattr(run_analysis, "TABLE_DIR", tmp_path)
    monkeypatch.setattr(run_analysis, "FIGURE_DIR", tmp_path)
    orders = pd.DataFrame(
        [
            ("1", "2020-01", 125, 1),
            ("2", "2019-12", 100, 1),
            ("3", "2020-02", 500, 0),
            ("4", "2020-03", 60, 1),
            ("5", "2020-04", 0, 1),
            ("6", "2020-05", 30, 1),
            ("7", "2020-06", 45, 1),
        ],
        columns=["order_id", "order_month", "order_revenue", "is_delivered"],
    ).assign(review_score=5, is_late_delivery=0)

    run_analysis.save_monthly_kpi(orders)

    growth = pd.read_csv(tmp_path / "monthly_kpi.csv", index_col="order_month")["mom_revenue_growth_pct"]
    assert growth.index.tolist() == ["2019-12", "2020-01", "2020-03", "2020-04", "2020-05", "2020-06"]
    assert growth.dropna().to_dict() == pytest.approx(
        {"2020-01": 25, "2020-04": -100, "2020-06": 50}
    )
