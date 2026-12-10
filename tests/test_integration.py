import os
import json
import pytest
from sqlalchemy import text
from src.config import engine, REPORTS, ROOT

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_INTEGRATION") != "1",
    reason="Requires built local PostgreSQL project",
)


def test_database_sales_reconcile_with_items():
    db = engine()
    with db.connect() as conn:
        row = conn.execute(text("""SELECT
            (SELECT COUNT(*) FROM commerce.orders), (SELECT COUNT(*) FROM commerce.order_mart),
            (SELECT SUM(merchandise_value) FROM commerce.order_mart),
            (SELECT SUM(price) FROM commerce.order_items)""")).one()
    db.dispose()
    assert row[0] == row[1]
    assert abs(row[2] - row[3]) < 0.01


def test_dashboard_filters_empty_state_and_prediction():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(ROOT / "app.py", default_timeout=60).run()
    assert not app.exception
    assert len(app.metric) >= 8
    app.button(key="FormSubmitter:prediction_form-Estimate delivery risk").click().run()
    assert not app.exception
    assert any(m.label == "Historical model risk score" for m in app.metric)
    app.sidebar.multiselect[0].set_value(["SP"]).run()
    assert not app.exception
    # A valid category and state can still have no matching orders in a narrow period.
    from datetime import date

    app.sidebar.date_input[0].set_value((date(2016, 9, 5), date(2016, 9, 5))).run()
    assert not app.exception
    assert len(app.warning) >= 1


def test_model_beats_prior_baseline_on_holdout_average_precision():
    report = json.loads((REPORTS / "model_metrics.json").read_text())
    assert (
        report["test"]["average_precision"]
        > report["baseline_test"]["average_precision"]
    )
