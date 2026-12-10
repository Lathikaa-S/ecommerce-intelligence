# Read the project one step at a time

This project was built with coding-assistant help. These notes are a study guide, not a substitute for running and understanding the code.

## 1. Start with the CSV

Run `python src/explore_orders.py`.

`pd.read_csv` reads a CSV into a DataFrame, which is a table in Python. `head()` shows the first five rows, `shape` gives its dimensions, `isna().sum()` counts blanks and `value_counts()` counts each order status.

Try changing `head()` to `head(10)`. Check that you understand why a canceled order might have no delivery date.

## 2. Follow one order through the pipeline

Open `src/pipeline.py`. Read these functions in order:

- `load_sources()`: read the nine files, convert dates and numbers, remove exact duplicates and check keys.
- `build_mart(tables)`: combine source data into one row per order.
- `publish(tables, mart)`: save the tables, relationships and SQL views in PostgreSQL.
- `main()`: call those steps and write the reports.

A **mart** here just means a table prepared for analysis. It is not another database product.

The important join rule: total items, payments and reviews separately before joining them to orders. Two items joined to two payments would create four rows and double-count item prices. The test `test_multiple_items_payments_reviews_do_not_multiply_sales` demonstrates this problem with a small example.

The `validate` argument in a pandas merge checks whether a join has the expected relationship. `many_to_one` means many item rows can refer to one product. `one_to_one` checks that each order has one summary row.

## 3. Read the SQL

Open `sql/analysis.sql` and start with the state-level delivery query.

`GROUP BY customer_state` forms a group for each state. `SUM(is_late)` counts late outcomes because their value is 1. `COUNT(is_late)` counts only known outcomes, ignoring missing values. `NULLIF(..., 0)` avoids dividing by zero.

Merchandise sales count item prices for delivered orders. They exclude freight and are not profit. Read `docs/data_dictionary.md` before describing the dashboard's numbers in an interview.

## 4. Understand the prediction experiment

Open `src/train_model.py`:

- `FEATURES` lists what the model can see at purchase time.
- `make_preprocessor()` fills missing values, scales numbers and converts categories into 0/1 columns.
- `temporal_split()` puts older purchases in training and newer purchases in validation/test. It also checks that earlier delivery labels were available before the next period.
- `choose_threshold()` tries validation cutoffs and keeps the one with the highest F1 score.
- `choose_model()` compares validation average precision.
- `evaluate()` reports performance. The test period is used after those choices.

`predict_proba(...)[0, 1]` takes the first order's score for class 1, meaning late delivery. The displayed score is not a calibrated delivery probability.

The validation score chooses the model; the later test score estimates how it performs on that separate period. Average precision is not classification accuracy. Do not describe 0.080 as 80% accuracy.

## 5. Follow the dashboard

Open `app.py` and begin at `main()` at the bottom.

It loads data, calls `filter_orders()`, calculates which orders are delivered, then displays the four pages. Each `show_...()` function draws one part of the dashboard. `show_prediction_form()` creates a one-row DataFrame and passes it to the saved model.

`st.cache_data` avoids rereading the same data on every interaction. The source mode is an argument to the cache, so PostgreSQL and snapshot results are kept separate. `st.cache_resource` keeps the loaded model in memory.

The public entrypoint, `streamlit_app.py`, selects snapshot mode. `src/dashboard_data.py` handles the difference between database data and the saved demo files.

## Five questions to answer without reading a script

1. Why does each order need exactly one row in the analysis table?
2. Why are missing delivery dates excluded from the late-rate denominator?
3. Why would reviews or actual delivery dates leak information into the model?
4. Why does the public app work while the Mac is off?
5. What happens if one validation check fails during a database refresh?

For a useful next exercise, change one chart or add one SQL question yourself, run the tests and write down what you changed and why.
