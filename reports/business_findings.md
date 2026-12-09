# Business findings

Computed from the full local Olist snapshot using PostgreSQL. Currency: Brazilian real (BRL).

- 99,441 total orders; 96,478 delivered.
- Delivered merchandise sales: BRL 13,221,498.11. This excludes freight, canceled and undelivered orders and is not net profit.
- Average delivered merchandise order value: BRL 137.04.
- Late rate among delivered orders with known outcomes: 6.77%. Late means arrival on a calendar day after the promised date.
- Largest category by delivered item sales: **health_beauty**, BRL 1,233,131.72.
- Among states with at least 500 known outcomes, **MA** has the highest observed late rate (17.43%, 717 known outcomes).

## Suggested decisions to investigate

1. Review capacity and carrier performance in high-delay states. Geography alone does not establish a cause.
2. Compare top categories' freight costs and delivery performance before changing promotions.
3. Use the risk model to prioritize a hypothetical review queue; first validate its precision/recall and alert workload.

## Interpretation limits

This is historical observational data, not a current operational feed. Boundary months are partial; do not interpret their month-over-month change as ordinary growth. Payment totals and merchandise sales use different definitions. Item-level category sales allocate each item to its actual category. Dashboard category filters use an order's highest-value item's category, keeping complete orders together. Missing delivery dates are retained and excluded from late-rate denominators rather than labeled on time.
