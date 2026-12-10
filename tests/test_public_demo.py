import pytest
from src.config import ROOT
from src.dashboard_data import read_dashboard_data, model_path


@pytest.mark.skipif(
    not (ROOT / "demo" / "orders.parquet").exists(),
    reason="Public snapshot not exported",
)
def test_public_entrypoint_without_database(monkeypatch):
    monkeypatch.setenv("DATA_SOURCE", "snapshot")
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql+psycopg://invalid:invalid@127.0.0.1:1/absent"
    )
    orders, items, source = read_dashboard_data()
    assert source == "Published snapshot"
    assert len(orders) == 99441
    assert orders.order_id.is_unique
    assert model_path().is_file()
    assert not {
        "customer_id",
        "customer_unique_id",
        "customer_zip_code_prefix",
        "review_comment_message",
    }.intersection(orders.columns)
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(ROOT / "streamlit_app.py", default_timeout=60).run()
    assert not app.exception
    assert any("Published snapshot" in c.value for c in app.caption)
    app.button(key="FormSubmitter:prediction_form-Estimate delivery risk").click().run()
    assert not app.exception
    assert any(m.label == "Historical model risk score" for m in app.metric)
