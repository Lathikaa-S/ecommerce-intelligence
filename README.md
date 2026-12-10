# E-commerce Sales & Delivery Intelligence

[Live demo](https://lathika-commerce-intelligence.streamlit.app/) · [GitHub](https://github.com/Lathikaa-S/ecommerce-intelligence)

A Python project that explores online shopping orders and estimates late-delivery risk using Olist's historical Brazilian e-commerce data.

The dashboard answers questions such as: Which categories sell the most? How do sales change each month? Which customer states have more late deliveries?

**Tools:** Python, pandas, SQL, PostgreSQL, scikit-learn, Streamlit and Plotly.

## How it works

```text
CSV files → cleaning and validation → PostgreSQL → SQL reports and dashboard
                                        ↓
                              delivery prediction model
```

The public demo reads a saved copy of the processed data and model. It works without my Mac or a live database. The PostgreSQL pipeline can be run separately using the original CSV files.

## Run the demo locally

Use Python 3.14. From the repository folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

Open http://localhost:8501. The included demo files are enough for the charts, filters, downloads and prediction form.

## Run the full pipeline

1. Download the [Olist dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) and put all nine CSV files directly in `data/raw/`.
2. Start PostgreSQL 16 or newer. On a local Mac server that uses your OS account, create this project's database:

   ```bash
   python -m src.setup_db
   ```

   For a different connection, copy `.env.example` to `.env` and set `DATABASE_URL`. Use a dedicated database: the pipeline replaces its own tables in the `commerce` schema.
3. Build the tables, reports and model:

   ```bash
   python -m src.run_all
   ```

4. Open the database-backed dashboard:

   ```bash
   DATA_SOURCE=postgres python -m streamlit run app.py
   ```

To update the public demo files after rebuilding, run `python -m src.export_demo`, then commit and push the changed files. Restart the app after retraining to reload its cached model.

Docker is an optional local database alternative; see [setup details](docs/setup.md).

## What the data shows

The included reports cover **99,441 orders**. Delivered merchandise sales total **BRL 13.22 million**, excluding freight. About **6.77%** of delivered orders with known delivery dates arrived late.

An order is late when it arrives on a calendar day after its promised date. Missing delivery dates stay missing; they are excluded from the late-rate calculation.

## About the model

The training script compares logistic regression and gradient boosting. Older purchases are used for training, followed by separate validation and test periods. Actual delivery dates and customer reviews are not prediction inputs.

The selected model has test average precision of **0.080**, compared with **0.043** for a simple baseline. Its precision is modest, so this is an experiment, not an operational delivery guarantee. Detailed results are in [model_metrics.json](reports/model_metrics.json).

## Where to start reading

| File | Purpose |
| --- | --- |
| `src/explore_orders.py` | First look at order rows, missing values and statuses |
| `src/pipeline.py` | Clean CSVs, join tables and load PostgreSQL |
| `sql/analysis.sql` | Business questions written as SQL queries |
| `src/train_model.py` | Prepare features, split by time and compare models |
| `app.py` | Dashboard pages and prediction form |
| `src/dashboard_data.py` | Choose database data or saved demo files |

For an explanation of the code, read the [code walkthrough](docs/code_walkthrough.md). The [data dictionary](docs/data_dictionary.md) explains the columns and metrics; [architecture notes](docs/architecture.md) explain the design choices.

## Check the project

```bash
python -m pytest -q
RUN_INTEGRATION=1 python -m pytest -q
```

The second command also needs the built PostgreSQL database. Tests cover order totals, delivery labels, chronological splits, dashboard filters and predictions. GitHub Actions runs the checks that do not require the local database.

## Data credit

Data: **Olist and contributors**, [Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), 2016–2018. The data and adapted demo snapshots use [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). This is a noncommercial learning project.
