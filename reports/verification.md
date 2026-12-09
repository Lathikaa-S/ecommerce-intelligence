# Local verification record (before GitHub publication)

- Verified locally on Apple Silicon, Python 3.14.6 and PostgreSQL 16.15.
- Full CSV → PostgreSQL → SQL analysis → model build completed.
- Data-quality report: passed; 99,441 order-mart rows.
- All seven pytest unit/integration checks passed.
- Snapshot rerun matched order counts, unique IDs and merchandise totals; see repeatability.json.
- Additional SQL analysis script executed successfully with ON_ERROR_STOP enabled.
- Dashboard observed in the in-app browser with live database totals and a successful prediction response.
- Virtual environment activation repaired and confirmed: python resolves inside the Desktop project's .venv.
- Model selected: logistic_regression; holdout AP 0.080, baseline AP 0.043; recall 29.8%, alert precision 6.7%.
- Docker alternative and GitHub Actions configuration supplied; those remote/container workflows were not run.
- Local application only. No public deployment, remote repository upload or recurring schedule enabled.
