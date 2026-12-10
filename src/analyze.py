"""Export reproducible SQL results and a concise business findings report."""

import pandas as pd
from sqlalchemy import text
from src.config import engine, REPORTS, ensure_directories

QUERIES = {
    "monthly_sales": "SELECT * FROM commerce.monthly_sales ORDER BY purchase_month",
    "category_sales": "SELECT * FROM commerce.category_sales ORDER BY merchandise_sales DESC",
    "state_delivery": """SELECT customer_state, COUNT(*) AS delivered_orders, COUNT(is_late) AS known_outcomes,
        100.0 * SUM(is_late) / NULLIF(COUNT(is_late), 0) AS late_pct FROM commerce.order_mart
        WHERE order_status = 'delivered' GROUP BY customer_state ORDER BY late_pct DESC""",
    "overview": """SELECT COUNT(*) AS total_orders,
        SUM(CASE WHEN order_status = 'delivered' THEN 1 ELSE 0 END) AS delivered_orders,
        SUM(CASE WHEN order_status = 'delivered' THEN merchandise_value ELSE 0 END) AS merchandise_sales,
        AVG(CASE WHEN order_status = 'delivered' THEN merchandise_value END) AS average_order_value,
        100.0 * SUM(CASE WHEN order_status = 'delivered' THEN is_late END) /
        NULLIF(COUNT(CASE WHEN order_status = 'delivered' THEN is_late END), 0) AS late_pct
        FROM commerce.order_mart""",
}


def main():
    ensure_directories()
    db = engine()
    with db.connect() as conn:
        frames = {}
        for name, query in QUERIES.items():
            frames[name] = pd.read_sql(text(query), conn)
    db.dispose()
    for name, frame in frames.items():
        frame.to_csv(REPORTS / f"{name}.csv", index=False)
    overview = frames["overview"].iloc[0]
    top_category = frames["category_sales"].iloc[0]
    states = frames["state_delivery"].query("known_outcomes >= 500")
    highest_delay_state = states.iloc[0]
    report = f"""# Business findings

Computed from the full local Olist snapshot using PostgreSQL. Currency: Brazilian real (BRL).

- {int(overview.total_orders):,} total orders; {int(overview.delivered_orders):,} delivered.
- Delivered merchandise sales: BRL {overview.merchandise_sales:,.2f}. This excludes freight, canceled and undelivered orders and is not net profit.
- Average delivered merchandise order value: BRL {overview.average_order_value:,.2f}.
- Late rate among delivered orders with known outcomes: {overview.late_pct:.2f}%. Late means arrival on a calendar day after the promised date.
- Largest category by delivered item sales: **{top_category.category}**, BRL {top_category.merchandise_sales:,.2f}.
- Among states with at least 500 known outcomes, **{highest_delay_state.customer_state}** has the highest observed late rate ({highest_delay_state.late_pct:.2f}%, {int(highest_delay_state.known_outcomes):,} known outcomes).

## Suggested decisions to investigate

1. Review capacity and carrier performance in high-delay states. Geography alone does not establish a cause.
2. Compare top categories' freight costs and delivery performance before changing promotions.
3. Use the risk model to prioritize a hypothetical review queue; first validate its precision/recall and alert workload.

## Interpretation limits

This is historical observational data, not a current operational feed. Boundary months are partial; do not interpret their month-over-month change as ordinary growth. Payment totals and merchandise sales use different definitions. Item-level category sales allocate each item to its actual category. Dashboard category filters use an order's highest-value item's category, keeping complete orders together. Missing delivery dates are retained and excluded from late-rate denominators rather than labeled on time.
"""
    (REPORTS / "business_findings.md").write_text(report)
    print(report)


if __name__ == "__main__":
    main()
