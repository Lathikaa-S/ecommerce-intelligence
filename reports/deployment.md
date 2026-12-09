# Public deployment verification

Live URL: https://lathika-commerce-intelligence.streamlit.app/

- Host: Streamlit Community Cloud; Python 3.14.
- Repository: Lathikaa-S/ecommerce-intelligence; branch main; entrypoint streamlit_app.py.
- Public sharing confirmed enabled in the hosting UI.
- Hosted dashboard displayed 99,441 orders, BRL 13.22M delivered merchandise sales and 6.8% late delivery rate.
- Hosted prediction form returned a risk score of 0.371 for the default hypothetical order, below its review threshold.
- The public demo reads the licensed historical snapshot and trained model; it does not require the owner's Mac or a hosted PostgreSQL database.
- The host selected pyarrow 24.0.0 for runtime compatibility in place of 26.0.1. The public app was verified with the host-selected version.
- The local PostgreSQL ETL, SQL queries and training workflow remain available in the repository.
