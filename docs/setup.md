# Extra setup details

## Python environment

The commands in the README use an activated virtual environment. On macOS, run `source .venv/bin/activate` again when you open a new terminal. If the project folder has moved and activation points to the old location, run `python3 -m venv .venv` from the project root, activate it and reinstall requirements if needed.

Alternatively, use `./.venv/bin/python3` instead of `python` in each command. Do not commit `.venv` or `.env`.

## PostgreSQL connection

The default URL is `postgresql+psycopg:///ecommerce_intelligence_portfolio`. It connects through a local Unix socket using your OS account. `src.setup_db` creates that database on an existing local server; it does not install or start PostgreSQL.

For other setups, copy `.env.example` to `.env` and change `DATABASE_URL`. SQLAlchemy uses this URL to create the connection. The psycopg driver communicates with PostgreSQL.

The pipeline manages its fixed tables and views inside the `commerce` schema. Use a separate project database. A full refresh replaces these tables within one transaction, so a failed database publication can roll back. CSV and report files are written after the database commit and are not covered by that transaction.

## Optional Docker database

```bash
docker compose up -d --wait
```

Copy `.env.example` to `.env` and select the Docker connection URL on port 5434. Docker creates the database automatically, so skip `python -m src.setup_db`. The sample credentials are only for a local demo. Docker configuration is supplied as an alternative; the original local verification used Homebrew PostgreSQL.

## Dashboard data modes

- `python -m streamlit run streamlit_app.py`: saved demo snapshot, no database required.
- `DATA_SOURCE=postgres python -m streamlit run app.py`: PostgreSQL is required; connection errors are not hidden.
- `python -m streamlit run app.py`: tries PostgreSQL, then the snapshot if there is no explicit database URL and the local database is unavailable.

After rebuilding, use the dashboard's refresh button to reload data. Restart Streamlit after retraining to reload the cached model. `python -m src.export_demo` refreshes the published Parquet files and saved model from the local pipeline outputs.

## Hosting

The Streamlit Community Cloud deployment uses `Lathikaa-S/ecommerce-intelligence`, branch `main`, entrypoint `streamlit_app.py` and Python 3.14. No database secrets are needed for the snapshot demo. It is not a hosted PostgreSQL service and does not receive new orders.

## Repeated builds

`sh scripts/run_pipeline.sh` runs the same batch build and stops if a command fails. No recurring schedule is enabled. The Olist dataset is static, so repeated builds show reproducibility rather than fresh data ingestion.
