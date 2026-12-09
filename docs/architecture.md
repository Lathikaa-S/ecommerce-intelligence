# Architecture and design choices

```mermaid
flowchart LR
    A[9 Olist CSV files] --> B[Python validation and cleaning]
    B --> C[PostgreSQL commerce schema]
    C --> D[One row per order mart]
    C --> E[SQL category and monthly views]
    D --> F[Streamlit sales and delivery dashboard]
    E --> G[Business findings and CSV exports]
    D --> H[Chronological ML experiment]
    H --> I[Saved preprocessing and model pipeline]
    I --> J[Interactive prediction form]
```

## Grains and joins

Orders and the mart have one row per order. Customers have one row per `customer_id`; a person may have several `customer_id` values, so repeat-buyer analysis uses `customer_unique_id`. Order items use `(order_id, order_item_id)`. Payments use `(order_id, payment_sequential)`. Reviews can repeat per order and use a generated review-row key. Geolocation is averaged per ZIP prefix, preserving ZIPs as strings including leading zeros.

Items, payments and reviews are aggregated independently before joining them to orders. Joining them raw would multiply rows and inflate sales. The category SQL view uses actual item categories. The mart's primary category is the category of its highest-value item, with item ID breaking ties.

## Refresh strategy

This is a full-snapshot batch pipeline, not a streaming or incremental ingestion system. Source checksums and row counts are recorded. Source validation finishes before database mutation. Publication uses a single PostgreSQL transaction, drops project-owned views and tables in dependency order, then recreates data, primary keys, foreign keys, indexes and analytical views. If publication fails, PostgreSQL rolls the transaction back. Successful reruns replace the same snapshot without duplicating rows. It only manages the fixed `commerce` schema tables in the configured database. Do not point it at another project's commerce schema.

The processed CSV and report are written after database commit; these filesystem artifacts are not part of the PostgreSQL transaction. A disk failure could leave them stale. The dashboard reads sales data from PostgreSQL; rerun the pipeline after resolving a filesystem error.

## Data-quality policy

Fail the build for missing required source files, invalid nonempty dates/numbers, missing/duplicate primary keys, orphan relationships or negative prices/freight/payment/weights. Remove exact duplicate rows from non-geolocation sources. Retain unknown dates, comments and attributes rather than fabricate them. Report missing delivery dates by status and negative delivery durations. Negative durations are excluded from modeling and duration histograms. Product categories without English translations retain their original name.

## Prediction timing

The experiment assumes the customer's location, items, seller assignments, freight cost and promised delivery date are available at checkout. It does not use reviews, fulfillment status, actual shipment/delivery timestamps or approval time. Those fields are used only for labels, filters or retrospective analysis. No historical seller outcome features are computed.

The earliest approximately 70% of eligible orders form training, the next 15% validation, and the latest 15% holdout. Cutoffs are purchase timestamps; tied timestamps stay together. Training labels must be observed before validation starts, and validation labels before holdout starts. Preprocessing learns only from training. Two candidates compete on validation average precision; each threshold is selected by validation F1. The holdout does not choose the model or threshold. The saved model remains fitted to the training period for consistency with its measured holdout results.

Average precision is prioritized because late orders are the minority. ROC AUC, precision, recall, F1 and a confusion matrix provide context. A prior-only classifier is the baseline. There is no claim that the risk score is calibrated, that the model generalizes to another marketplace, or that it improves delivery outcomes.
