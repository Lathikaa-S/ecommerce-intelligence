import pandas as pd
from src.pipeline import late_labels, build_mart
from src.train_model import FEATURES, temporal_split


def test_late_label_uses_calendar_day_and_preserves_unknown():
    actual = pd.Series(pd.to_datetime(["2018-01-02 23:59", "2018-01-03 00:01", None]))
    promised = pd.Series(pd.to_datetime(["2018-01-02", "2018-01-02", "2018-01-02"]))
    values = late_labels(actual, promised)
    assert values.iloc[:2].tolist() == [0, 1]
    assert pd.isna(values.iloc[2])


def test_multiple_items_payments_reviews_do_not_multiply_sales():
    order = pd.DataFrame(
        {
            "order_id": ["o1"],
            "customer_id": ["c1"],
            "order_status": ["delivered"],
            "order_purchase_timestamp": pd.to_datetime(["2018-01-01"]),
            "order_delivered_customer_date": pd.to_datetime(["2018-01-03"]),
            "order_estimated_delivery_date": pd.to_datetime(["2018-01-04"]),
        }
    )
    tables = {
        "orders": order,
        "customers": pd.DataFrame({"customer_id": ["c1"], "customer_state": ["SP"]}),
        "order_items": pd.DataFrame(
            {
                "order_id": ["o1", "o1"],
                "order_item_id": [1, 2],
                "product_id": ["p1", "p2"],
                "seller_id": ["s1", "s1"],
                "price": [100.0, 50.0],
                "freight_value": [10.0, 5.0],
            }
        ),
        "products": pd.DataFrame(
            {
                "product_id": ["p1", "p2"],
                "product_category_name": ["a", "b"],
                "product_weight_g": [100.0, 200.0],
            }
        ),
        "category_translation": pd.DataFrame(
            {
                "product_category_name": ["a", "b"],
                "product_category_name_english": ["alpha", "beta"],
            }
        ),
        "sellers": pd.DataFrame({"seller_id": ["s1"], "seller_state": ["SP"]}),
        "order_payments": pd.DataFrame(
            {"order_id": ["o1", "o1"], "payment_value": [100.0, 65.0]}
        ),
        "order_reviews": pd.DataFrame(
            {"order_id": ["o1", "o1"], "review_score": [4.0, 2.0]}
        ),
    }
    mart = build_mart(tables)
    assert len(mart) == 1
    assert mart.iloc[0].merchandise_value == 150.0
    assert mart.iloc[0].payment_value == 165.0
    assert mart.iloc[0].review_score == 3.0
    assert mart.iloc[0].primary_category == "alpha"


def test_checkout_features_exclude_future_information():
    forbidden = {
        "order_status",
        "is_late",
        "review_score",
        "delivery_days",
        "order_delivered_customer_date",
        "order_delivered_carrier_date",
        "order_approved_at",
        "order_id",
        "customer_unique_id",
    }
    assert not forbidden.intersection(FEATURES)


def test_temporal_split_uses_only_labels_observed_by_cutoff():
    dates = pd.date_range("2017-01-01", periods=100)
    data = pd.DataFrame(
        {
            "order_id": range(100),
            "order_purchase_timestamp": dates,
            "order_delivered_customer_date": dates + pd.Timedelta(days=2),
            "is_late": [0, 1] * 50,
        }
    )
    train, val, test, val_start, test_start = temporal_split(data)
    assert train.order_purchase_timestamp.max() < val.order_purchase_timestamp.min()
    assert val.order_purchase_timestamp.max() < test.order_purchase_timestamp.min()
    assert train.order_delivered_customer_date.max() < val_start
    assert val.order_delivered_customer_date.max() < test_start
