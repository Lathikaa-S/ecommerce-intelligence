# E-commerce Sales & Delivery Intelligence

**[Live demo](https://lathika-commerce-intelligence.streamlit.app/) · [GitHub repository](https://github.com/Lathikaa-S/ecommerce-intelligence)**

A data portfolio project combining a validated PostgreSQL pipeline, SQL business analysis, an interactive Streamlit dashboard and a chronological delivery-risk experiment.

**Stack:** Python · pandas · PostgreSQL · SQLAlchemy · scikit-learn · Plotly · Streamlit · pytest

## Public demo and deployment

The `streamlit_app.py` entrypoint runs a read-only historical snapshot, including working dashboard filters and the trained prediction model. It requires no database credentials. `app.py` uses PostgreSQL locally; automatic mode can fall back to the snapshot only when no database URL was explicitly configured. Set `DATA_SOURCE=postgres` to require PostgreSQL.

Deploy on Streamlit Community Cloud with repository `Lathikaa-S/ecommerce-intelligence`, branch `main`, entrypoint `streamlit_app.py`, and Python **3.14** in Advanced settings. No secrets are needed for the public demo. The public host serves derived Parquet assets under the Olist source license; it does not run a live PostgreSQL service or ingest new orders.

To run the public version locally:

```bash
./.venv/bin/python3 -m streamlit run streamlit_app.py
```

After rebuilding data and the model, refresh published assets with `./.venv/bin/python3 -m src.export_demo`. Then commit and push the changes.

## Run locally

```bash
cd ecommerce-intelligence
./.venv/bin/python3 -m streamlit run app.py
```

Open http://localhost:8501. If a dashboard is already running there, use its existing page.

Rebuild the database, SQL findings and model:

```bash
./.venv/bin/python3 -m src.run_all
```

Refresh dashboard database data using its sidebar button after rebuilding. Restart Streamlit after retraining to reload the cached model.

[![Project checks](https://github.com/Lathikaa-S/ecommerce-intelligence/actions/workflows/checks.yml/badge.svg)](https://github.com/Lathikaa-S/ecommerce-intelligence/actions/workflows/checks.yml)

## Skills demonstrated

| Role | Evidence |
| --- | --- |
| Data analyst | Monthly/category SQL views, late rates, business findings, dashboard filters and exports |
| Data engineer | Nine-source ingestion, checksums, quality checks, primary/foreign keys, transactional full refresh and logs |
| Data scientist | Purchase-time features, chronological validation, baseline comparison, holdout evaluation and prediction form |

## Reproduce elsewhere

1. Install Python 3.14 and PostgreSQL 16+, or use the Docker database below.
2. From the project folder, run:

   ```bash
   python3 -m venv .venv
   ./.venv/bin/python3 -m pip install -r requirements.txt
   ```

3. Download [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). Put all nine original CSV files directly in `data/raw/`, without renaming. Data attribution: Olist and contributors. Source license: [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Raw files are excluded from Git; derived data remains subject to the source license. This is an educational, noncommercial demonstration.
4. Choose a PostgreSQL setup:

   **Existing macOS server:** start PostgreSQL, then run `./.venv/bin/python3 -m src.setup_db`. It creates the dedicated `ecommerce_intelligence_portfolio` database using your OS role. The default connection uses a local Unix socket. For other credentials, copy `.env.example` to `.env` and set `DATABASE_URL`.

   **Docker:** run `docker compose up -d --wait`. Copy `.env.example` to `.env` and use its Docker URL on port 5434. Compose creates the database; skip `src.setup_db`. The sample credentials are for a localhost-only demo. This alternative is supplied but was not used for the verified Mac run.

5. Run `./.venv/bin/python3 -m src.run_all`, then start Streamlit.

The pipeline manages fixed tables inside the `commerce` schema. Use a dedicated database. Direct dependencies are pinned in `requirements.txt`; `requirements-lock.txt` records the full verified Apple Silicon/Python 3.14 environment. Other platforms may use different wheels.

## Files

```text
app.py                       Sales, delivery, prediction and quality dashboard
src/explore_orders.py        Beginner-friendly orders exploration
src/setup_db.py              Dedicated database creation on existing local server
src/pipeline.py              CSV validation, cleaning, order mart and DB publication
src/analyze.py               SQL exports and measured business findings
src/train_model.py           Chronological model comparison and evaluation
src/run_all.py               Pipeline → analysis → training
sql/views.sql                Monthly sales and actual-item category views
sql/analysis.sql             Growth, categories, states, repeat buyers and reviews
scripts/run_pipeline.sh      Scheduler-ready build entrypoint
compose.yaml                 Optional local PostgreSQL container
.github/workflows/checks.yml Unit-test CI for pushes and pull requests
reports/                     Quality, model metrics, SQL exports and findings
models/                      Trained model bundle, excluded from Git
logs/                        Pipeline log, excluded from Git
```

## Metric definitions

- Merchandise sales: sum of item prices for delivered orders, excluding freight; gross merchandise value, not profit or company net revenue.
- Average order value: mean merchandise_value among delivered orders with recorded items.
- Late delivery: customer delivery calendar date is after the promised calendar date. Same-day evening arrivals count as on time.
- Late rate: late delivered orders divided by delivered orders with known outcomes. Missing delivery dates remain missing and are excluded from the denominator.
- Primary category: category of the order's highest-value item, with item sequence breaking ties. Category filters select complete orders; the category chart then allocates selected items to their actual categories.

Items, payments and reviews are aggregated separately before joining to orders, preventing sales inflation from many-to-many joins. The order mart preserves one row per source order. ZIP prefixes remain strings. Exact duplicate source rows are removed, while geolocation observations are averaged per ZIP prefix. See `docs/data_dictionary.md`.

## Prediction experiment

The target is late delivery among delivered orders with valid dates and item data. Inputs assumed available at checkout include location, seller state, product category, item value, freight, counts, weight, promised lead time and purchase calendar fields. Actual delivery dates, carrier dates, reviews, status and approval time are excluded from prediction inputs.

Approximately the earliest 70% of eligible purchases form training, the next 15% validation, and the latest 15% holdout. Training/validation labels must be observed before the next boundary. Preprocessing fits only on training. Logistic regression and gradient boosting compete on validation average precision; validation F1 chooses thresholds. Only then is the selected model evaluated on holdout against a prior-only baseline. The saved model remains fitted on training to preserve consistency with its reported experiment.

Scores are not calibrated probabilities. Historical 2016–2018 data, delivered-only selection, label-availability filtering and incomplete final outcomes limit generalization. No live integration, commercial impact or production readiness is claimed. Full split sizes and metrics are in `reports/model_metrics.json`; design details are in `docs/architecture.md`.

## Checks

```bash
# Unit tests, no dataset/database required
./.venv/bin/python3 -m pytest -q

# Built database, model and dashboard integration checks
RUN_INTEGRATION=1 ./.venv/bin/python3 -m pytest -q

# Additional SQL analyses (default local setup)
psql -d ecommerce_intelligence_portfolio -f sql/analysis.sql
```

Checks cover calendar-day labels, safe aggregation, feature leakage, time boundaries, database sales reconciliation, dashboard rendering, prediction submission, state filtering and empty results. Snapshot repeatability is checked by rebuilding and comparing counts/sales totals. GitHub Actions runs unit checks on pushes and pull requests. Integration checks require the downloaded dataset and a local PostgreSQL database.

## Operations and learning

`sh scripts/run_pipeline.sh` is a fail-fast scheduler entrypoint. No recurring schedule is enabled. The source snapshot is static; rebuilding demonstrates reproducibility, not new incoming orders. Database publication is atomic; CSV/report writes occur after commit and are not part of the database transaction. If disk writes fail, resolve the error and rerun.

Start with `src/explore_orders.py`, then the data dictionary, pipeline, SQL and model code. Read `docs/interview_guide.md` before presenting the assistant-supported work. Future work could include incremental ingestion, orchestration, monitoring, calibration and secure deployment.
