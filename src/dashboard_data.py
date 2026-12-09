"""Read live PostgreSQL results locally or a portable, read-only demo snapshot."""
import os
import pandas as pd
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from src.config import ROOT, MODELS, engine

DEMO = ROOT / "demo"

def read_snapshot():
    return pd.read_parquet(DEMO / "orders.parquet"), pd.read_parquet(DEMO / "items.parquet"), "Published snapshot"

def read_dashboard_data(mode=None):
    mode = (mode or os.getenv("DATA_SOURCE", "auto")).lower()
    if mode not in {"auto", "postgres", "snapshot"}:
        raise ValueError("DATA_SOURCE must be auto, postgres or snapshot")
    if mode == "snapshot":
        return read_snapshot()
    db = engine()
    try:
        with db.connect() as conn:
            orders = pd.read_sql(text("SELECT * FROM commerce.order_mart"), conn)
            items = pd.read_sql(text("""SELECT i.order_id, i.price,
                COALESCE(tr.product_category_name_english, p.product_category_name, 'unknown') AS category
                FROM commerce.order_items i JOIN commerce.products p USING (product_id)
                LEFT JOIN commerce.category_translation tr USING (product_category_name)"""), conn)
        orders["order_purchase_timestamp"] = pd.to_datetime(orders.order_purchase_timestamp)
        return orders, items, "PostgreSQL"
    except SQLAlchemyError:
        # Never hide an explicitly configured database failure.
        if mode != "auto" or os.getenv("DATABASE_URL") or not (DEMO / "orders.parquet").exists():
            raise
        return read_snapshot()
    finally:
        db.dispose()

def model_path():
    if os.getenv("DATA_SOURCE", "auto").lower() == "snapshot":
        return DEMO / "delivery_risk.joblib"
    local = MODELS / "delivery_risk.joblib"
    return local if local.exists() else DEMO / "delivery_risk.joblib"
