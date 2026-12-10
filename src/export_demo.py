"""Export only the columns needed by the public read-only dashboard."""

import hashlib
import json
import shutil
from datetime import datetime, timezone
from src.config import MODELS
from src.dashboard_data import DEMO, read_dashboard_data

ORDER_COLUMNS = [
    "order_id",
    "order_status",
    "order_purchase_timestamp",
    "customer_state",
    "primary_category",
    "primary_seller_state",
    "merchandise_value",
    "freight_value",
    "purchase_month",
    "is_late",
    "delivery_days",
    "review_score",
]


def main():
    # Export from PostgreSQL explicitly, even if this shell was used to run the demo.
    orders, items, _ = read_dashboard_data(mode="postgres")
    DEMO.mkdir(exist_ok=True)
    orders[ORDER_COLUMNS].to_parquet(DEMO / "orders.parquet", index=False)
    items.to_parquet(DEMO / "items.parquet", index=False)
    shutil.copy2(MODELS / "delivery_risk.joblib", DEMO / "delivery_risk.joblib")
    manifest = {
        "exported_at_utc": datetime.now(timezone.utc).isoformat(),
        "orders": len(orders),
        "items": len(items),
        "source": "https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce",
        "attribution": "Olist and contributors",
        "license": "CC BY-NC-SA 4.0",
        "license_url": "https://creativecommons.org/licenses/by-nc-sa/4.0/",
        "description": "Read-only noncommercial educational snapshot derived by aggregating Olist source data. No live incoming orders.",
        "files": {},
    }
    for filename in ("orders.parquet", "items.parquet", "delivery_risk.joblib"):
        file_path = DEMO / filename
        manifest["files"][filename] = {
            "bytes": file_path.stat().st_size,
            "sha256": hashlib.sha256(file_path.read_bytes()).hexdigest(),
        }
    (DEMO / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
