"""Validate CSVs, build one-row-per-order mart, publish atomically to PostgreSQL."""

import hashlib
import json
import logging
from datetime import datetime, timezone
import pandas as pd
from sqlalchemy import text, Numeric
from src.config import RAW, PROCESSED, REPORTS, ROOT, SCHEMA, engine, ensure_directories

FILES = {
    "customers": "olist_customers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
    "geolocation": "olist_geolocation_dataset.csv",
}
KEYS = {
    "customers": ["customer_id"],
    "products": ["product_id"],
    "sellers": ["seller_id"],
    "orders": ["order_id"],
    "order_items": ["order_id", "order_item_id"],
    "order_payments": ["order_id", "payment_sequential"],
    "category_translation": ["product_category_name"],
}
NUMERIC = {
    "order_item_id",
    "price",
    "freight_value",
    "payment_sequential",
    "payment_installments",
    "payment_value",
    "review_score",
    "product_name_lenght",
    "product_description_lenght",
    "product_photos_qty",
    "product_weight_g",
    "product_length_cm",
    "product_height_cm",
    "product_width_cm",
    "geolocation_lat",
    "geolocation_lng",
}
DATE_COLUMNS = {
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
    "shipping_limit_date",
    "review_creation_date",
    "review_answer_timestamp",
}


def late_labels(actual, promised):
    """Promises are calendar dates: delivery later the same day is on time."""
    result = pd.Series(pd.NA, index=actual.index, dtype="Int64")
    valid = actual.notna() & promised.notna()
    result.loc[valid] = (
        actual.loc[valid].dt.normalize() > promised.loc[valid].dt.normalize()
    ).astype(int)
    return result


def load_sources():
    tables, quality = {}, {}
    for name, filename in FILES.items():
        path = RAW / filename
        if not path.exists():
            raise FileNotFoundError(
                f"Missing {path}. Download all 9 Olist CSVs; see README."
            )
        # Read IDs and ZIP prefixes as text so leading zeroes are not lost.
        frame = pd.read_csv(path, dtype=str)
        raw_rows = len(frame)
        duplicate_rows = int(frame.duplicated().sum())
        # Geolocation repeats represent multiple observations; aggregate below.
        if name != "geolocation":
            frame = frame.drop_duplicates().copy()
        invalid = {}
        for col in frame.columns:
            original = frame[col]
            if col in DATE_COLUMNS:
                parsed = pd.to_datetime(original, errors="coerce")
            elif col in NUMERIC:
                parsed = pd.to_numeric(original, errors="coerce")
            else:
                continue

            # A blank value is allowed. A nonblank value that cannot be parsed is an error.
            invalid[col] = int((original.notna() & parsed.isna()).sum())
            frame[col] = parsed
        if any(invalid.values()):
            raise ValueError(
                f"Invalid non-empty date/numeric values in {name}: {invalid}"
            )
        keys = KEYS.get(name)
        if keys and (frame[keys].isna().any().any() or frame.duplicated(keys).any()):
            raise ValueError(f"Missing or duplicate primary key in {name}: {keys}")
        for col in ("price", "freight_value", "payment_value", "product_weight_g"):
            if col in frame and (frame[col].dropna() < 0).any():
                raise ValueError(f"Negative {col} in {name}")
        quality[name] = {
            "source_rows": raw_rows,
            "exact_duplicate_rows": duplicate_rows,
            "missing": {c: int(v) for c, v in frame.isna().sum().items()},
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
        if name == "geolocation":
            frame = frame.groupby("geolocation_zip_code_prefix", as_index=False).agg(
                geolocation_lat=("geolocation_lat", "mean"),
                geolocation_lng=("geolocation_lng", "mean"),
            )
        if name == "order_reviews":
            # One order can have multiple reviews. Preserve that grain with a surrogate key.
            frame.insert(0, "review_row_id", range(1, len(frame) + 1))
        quality[name]["loaded_rows"] = len(frame)
        tables[name] = frame
        logging.info("Validated %s: %s rows", name, len(frame))
    relations = [
        ("orders", "customer_id", "customers", "customer_id"),
        ("order_items", "order_id", "orders", "order_id"),
        ("order_items", "product_id", "products", "product_id"),
        ("order_items", "seller_id", "sellers", "seller_id"),
        ("order_payments", "order_id", "orders", "order_id"),
        ("order_reviews", "order_id", "orders", "order_id"),
    ]
    # For example, every item must refer to an order that exists in the orders table.
    for child, key, parent, parent_key in relations:
        missing = ~tables[child][key].isin(tables[parent][parent_key])
        if missing.any():
            raise ValueError(f"{int(missing.sum())} orphan keys: {child}.{key}")
    return tables, quality


def build_mart(tables):
    """Combine the source tables into a summary with exactly one row per order."""
    items = tables["order_items"].merge(
        tables["products"], on="product_id", validate="many_to_one"
    )
    items = items.merge(
        tables["category_translation"],
        on="product_category_name",
        how="left",
        validate="many_to_one",
    )
    items = items.merge(
        tables["sellers"][["seller_id", "seller_state"]],
        on="seller_id",
        validate="many_to_one",
    )
    items["category"] = (
        items["product_category_name_english"]
        .fillna(items["product_category_name"])
        .fillna("unknown")
    )
    # Total each source separately: joining items to payments first would multiply rows.
    totals = items.groupby("order_id", as_index=False).agg(
        item_count=("order_item_id", "count"),
        seller_count=("seller_id", "nunique"),
        merchandise_value=("price", "sum"),
        freight_value=("freight_value", "sum"),
        mean_product_weight_g=("product_weight_g", "mean"),
    )
    # Highest-value item represents primary category/seller; all items still contribute to totals.
    primary = items.sort_values(
        ["order_id", "price", "order_item_id"], ascending=[True, False, True]
    ).drop_duplicates("order_id")
    primary = primary[["order_id", "category", "seller_state"]].rename(
        columns={"category": "primary_category", "seller_state": "primary_seller_state"}
    )
    payments = (
        tables["order_payments"]
        .groupby("order_id", as_index=False)
        .agg(payment_value=("payment_value", "sum"))
    )
    reviews = (
        tables["order_reviews"]
        .groupby("order_id", as_index=False)
        .agg(review_score=("review_score", "mean"))
    )
    mart = tables["orders"].merge(
        tables["customers"], on="customer_id", how="left", validate="many_to_one"
    )
    for table in (totals, primary, payments, reviews):
        mart = mart.merge(table, on="order_id", how="left", validate="one_to_one")
    mart["is_late"] = late_labels(
        mart["order_delivered_customer_date"], mart["order_estimated_delivery_date"]
    )
    mart.loc[mart["order_status"] != "delivered", "is_late"] = pd.NA
    mart["delivery_days"] = (
        mart["order_delivered_customer_date"] - mart["order_purchase_timestamp"]
    ).dt.total_seconds() / 86400
    mart["promised_days"] = (
        mart["order_estimated_delivery_date"].dt.normalize()
        - mart["order_purchase_timestamp"].dt.normalize()
    ).dt.days
    mart["purchase_month"] = mart["order_purchase_timestamp"].dt.strftime("%Y-%m")
    mart["purchase_weekday"] = mart["order_purchase_timestamp"].dt.day_of_week
    mart["purchase_hour"] = mart["order_purchase_timestamp"].dt.hour
    mart["purchase_month_number"] = mart["order_purchase_timestamp"].dt.month
    if len(mart) != len(tables["orders"]) or mart["order_id"].duplicated().any():
        raise ValueError("Order mart changed order grain")
    return mart


def publish(tables, mart):
    db = engine()
    with db.begin() as conn:
        conn.execute(text(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}"))
        # A transaction makes this full snapshot refresh atomic to dashboard readers.
        conn.execute(
            text("DROP VIEW IF EXISTS commerce.monthly_sales, commerce.category_sales")
        )
        names = [
            "order_mart",
            "order_reviews",
            "order_payments",
            "order_items",
            "orders",
            "customers",
            "products",
            "sellers",
            "category_translation",
            "geolocation",
        ]
        for name in names:
            conn.execute(text(f'DROP TABLE IF EXISTS {SCHEMA}."{name}"'))
        for name, frame in {**tables, "order_mart": mart}.items():
            money = {
                c: Numeric(14, 2)
                for c in frame
                if c in {"price", "freight_value", "payment_value", "merchandise_value"}
            }
            frame.to_sql(
                name, conn, schema=SCHEMA, index=False, chunksize=2000, dtype=money
            )
        for name, keys in {
            **KEYS,
            "order_reviews": ["review_row_id"],
            "geolocation": ["geolocation_zip_code_prefix"],
            "order_mart": ["order_id"],
        }.items():
            cols = ", ".join(keys)
            conn.execute(text(f"ALTER TABLE {SCHEMA}.{name} ADD PRIMARY KEY ({cols})"))
        for child, key, parent in [
            ("orders", "customer_id", "customers"),
            ("order_items", "order_id", "orders"),
            ("order_items", "product_id", "products"),
            ("order_items", "seller_id", "sellers"),
            ("order_payments", "order_id", "orders"),
            ("order_reviews", "order_id", "orders"),
            ("order_mart", "order_id", "orders"),
        ]:
            conn.execute(
                text(
                    f"ALTER TABLE {SCHEMA}.{child} ADD FOREIGN KEY ({key}) REFERENCES {SCHEMA}.{parent} ({key})"
                )
            )
        conn.execute(
            text(
                "CREATE INDEX ix_order_mart_purchase ON commerce.order_mart(order_purchase_timestamp)"
            )
        )
        conn.execute(
            text(
                "CREATE INDEX ix_order_mart_state ON commerce.order_mart(customer_state)"
            )
        )
        for statement in (ROOT / "sql" / "views.sql").read_text().split(";"):
            if statement.strip():
                conn.execute(text(statement))
    db.dispose()


def main():
    ensure_directories()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(ROOT / "logs" / "pipeline.log"),
        ],
    )
    try:
        tables, quality = load_sources()
        mart = build_mart(tables)
        publish(tables, mart)
        mart.to_csv(PROCESSED / "order_mart.csv", index=False)
        report = {
            "completed_at_utc": datetime.now(timezone.utc).isoformat(),
            "status": "passed",
            "tables": quality,
            "order_mart_rows": len(mart),
            "missing_dates_by_status": mart.groupby("order_status")[
                "order_delivered_customer_date"
            ]
            .apply(lambda s: int(s.isna().sum()))
            .to_dict(),
            "negative_delivery_durations": int((mart.delivery_days < 0).sum()),
        }
        (REPORTS / "data_quality.json").write_text(json.dumps(report, indent=2))
        logging.info(
            "Published %s orders to PostgreSQL; quality report saved", len(mart)
        )
    except Exception:
        logging.exception(
            "Pipeline failed; database publication transaction rolled back if active"
        )
        raise


if __name__ == "__main__":
    main()
