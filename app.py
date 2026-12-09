"""Interactive portfolio dashboard. Run: python3 -m streamlit run app.py"""
import json
from datetime import date
import joblib
import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import text
from src.config import REPORTS, MODELS, engine
from src.train_model import NUMERIC_FEATURES, CATEGORICAL_FEATURES

st.set_page_config(page_title="Commerce Intelligence", page_icon="📦", layout="wide")
st.markdown("""<style>
.block-container {padding-top:2.3rem; max-width:1450px;}
[data-testid="stMetric"] {background:#141f32;border:1px solid #25344a;border-radius:12px;padding:18px;}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] > div {font-size:clamp(1.05rem,2vw,1.65rem)!important;}
h1 {letter-spacing:-1.5px;} .eyebrow {color:#41d7bf;font-size:12px;letter-spacing:3px;font-weight:700;}
</style>""", unsafe_allow_html=True)
COLORS = ["#41d7bf", "#6f9dff", "#f4bd62", "#f17b8d", "#b4a0ff"]

@st.cache_data(ttl=300)
def load_data():
    db = engine()
    try:
        with db.connect() as conn:
            orders = pd.read_sql(text("SELECT * FROM commerce.order_mart"), conn)
            items = pd.read_sql(text("""SELECT i.order_id, i.price,
                COALESCE(tr.product_category_name_english, p.product_category_name, 'unknown') AS category
                FROM commerce.order_items i JOIN commerce.products p USING (product_id)
                LEFT JOIN commerce.category_translation tr USING (product_category_name)"""), conn)
    finally:
        db.dispose()
    orders["order_purchase_timestamp"] = pd.to_datetime(orders.order_purchase_timestamp)
    return orders, items

@st.cache_resource
def load_model():
    return joblib.load(MODELS / "delivery_risk.joblib")

def chart(fig):
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin=dict(l=10, r=10, t=40, b=10), font=dict(family="Arial", color="#dce6f3"))
    st.plotly_chart(fig, width="stretch")

def money(value):
    return f"R$ {value / 1_000_000:.2f}M" if abs(value) >= 1_000_000 else f"R$ {value:,.0f}"

st.markdown('<div class="eyebrow">OLIST • DATA PORTFOLIO</div>', unsafe_allow_html=True)
st.title("Commerce Intelligence")
st.write("Understand sales. Investigate delivery delays. Explore order risk.")
st.caption("Historical Brazilian marketplace orders · 2016–2018 · Currency: BRL · Local PostgreSQL")
try:
    orders, items = load_data()
except Exception:
    st.error("The project database is unavailable or has not been built. Start PostgreSQL, then run the build command below.")
    st.code("./.venv/bin/python3 -m src.run_all", language="bash")
    st.stop()

with st.sidebar:
    st.header("Explore the data")
    if st.button("Refresh database data"):
        st.cache_data.clear()
        st.rerun()
    dates = st.date_input("Purchase date range", value=(orders.order_purchase_timestamp.min().date(), orders.order_purchase_timestamp.max().date()),
                          min_value=orders.order_purchase_timestamp.min().date(), max_value=orders.order_purchase_timestamp.max().date())
    states = st.multiselect("Customer states", sorted(orders.customer_state.dropna().unique()))
    categories = st.multiselect("Primary order categories", sorted(orders.primary_category.dropna().unique()))
    st.caption("No selection means all. Primary category = category of the highest-value item in each order.")
    st.divider()
    st.markdown("**Data → SQL → Insights → Prediction**")
    st.caption("Data: Olist on Kaggle · CC BY-NC-SA 4.0")
    st.link_button("Dataset & attribution", "https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce")

filtered = orders.copy()
if isinstance(dates, (tuple, list)) and len(dates) == 2:
    filtered = filtered[filtered.order_purchase_timestamp.dt.date.between(dates[0], dates[1])]
if states:
    filtered = filtered[filtered.customer_state.isin(states)]
if categories:
    filtered = filtered[filtered.primary_category.isin(categories)]
if filtered.empty:
    st.warning("No orders match these filters. Broaden the dates, states or categories.")
    st.stop()
delivered = filtered[filtered.order_status == "delivered"]
known = delivered[delivered.is_late.notna()]
metrics = st.columns(4)
metrics[0].metric("Orders in selection", f"{len(filtered):,}")
metrics[1].metric("Delivered sales", money(delivered.merchandise_value.sum()), help=f"Delivered merchandise sales, excluding freight: BRL {delivered.merchandise_value.sum():,.2f}")
metrics[2].metric("Avg. order value", money(delivered.merchandise_value.mean()) if delivered.merchandise_value.notna().any() else "—", help="Delivered merchandise sales per order with recorded item values.")
metrics[3].metric("Late delivery rate", f"{known.is_late.mean():.1%}" if len(known) else "—")
st.caption(f"Sales exclude freight and non-delivered orders. Late-rate denominator: {len(known):,} known delivered outcomes. Arrivals on the promised calendar date count as on time.")
overview, delivery, model_tab, quality = st.tabs(["Sales overview", "Delivery performance", "Prediction lab", "Pipeline & quality"])

with overview:
    st.subheader("Sales over time")
    monthly = delivered.groupby("purchase_month", as_index=False).agg(merchandise_sales=("merchandise_value", "sum"), orders=("order_id", "count"))
    chart(px.bar(monthly, x="purchase_month", y="merchandise_sales", labels={"purchase_month": "Purchase month", "merchandise_sales": "Merchandise sales (BRL)"},
                 color_discrete_sequence=COLORS, hover_data=["orders"]))
    st.caption("First and last months, and months cut by your date filter, may be partial.")
    left, right = st.columns([1.3, 1])
    with left:
        st.subheader("Top product categories")
        actual_items = items[items.order_id.isin(delivered.order_id)]
        top = actual_items.groupby("category", as_index=False).price.sum().nlargest(10, "price").sort_values("price")
        chart(px.bar(top, x="price", y="category", orientation="h", color_discrete_sequence=COLORS,
                     labels={"price": "Item sales (BRL)", "category": ""}))
        st.caption("Each item is allocated to its actual product category, within the selected orders.")
    with right:
        st.subheader("Order status")
        statuses = filtered.order_status.value_counts().rename_axis("status").reset_index(name="orders")
        chart(px.pie(statuses, names="status", values="orders", hole=.65, color_discrete_sequence=COLORS))
    st.subheader("Explore orders")
    display_columns = ["order_id", "order_status", "customer_state", "primary_category", "merchandise_value", "freight_value", "purchase_month", "is_late"]
    st.dataframe(filtered[display_columns].head(500), hide_index=True, width="stretch")
    st.download_button("Download selected order metrics", filtered[display_columns].to_csv(index=False), "selected_orders.csv", "text/csv")

with delivery:
    st.subheader("Where do delays concentrate?")
    state = known.groupby("customer_state", as_index=False).agg(known_orders=("order_id", "count"), late_rate=("is_late", "mean"))
    chart(px.bar(state.sort_values("late_rate", ascending=False), x="customer_state", y="late_rate", hover_data=["known_orders"],
                 color_discrete_sequence=[COLORS[2]], labels={"customer_state": "Customer state", "late_rate": "Late delivery share"}))
    st.caption("Small groups have less stable rates. State differences describe an association and do not establish a cause.")
    a, b = st.columns(2)
    with a:
        st.subheader("Delivery duration")
        durations = delivered[delivered.delivery_days.ge(0)]
        chart(px.histogram(durations, x="delivery_days", nbins=60, color_discrete_sequence=COLORS,
                           labels={"delivery_days": "Days from purchase to delivery"}))
    with b:
        st.subheader("Review scores by delivery outcome")
        reviewed = known[known.review_score.notna()].copy()
        reviewed["outcome"] = reviewed.is_late.map({0: "On time", 1: "Late"})
        scores = reviewed.groupby("outcome", as_index=False).agg(mean_review=("review_score", "mean"), reviewed_orders=("order_id", "count"))
        chart(px.bar(scores, x="outcome", y="mean_review", hover_data=["reviewed_orders"], range_y=[0, 5], color_discrete_sequence=[COLORS[1]],
                     labels={"outcome": "", "mean_review": "Mean review score (1–5)"}))

with model_tab:
    st.subheader("A delivery-risk experiment")
    st.caption("This section uses a fixed chronological experiment, independent of sidebar filters.")
    if not (REPORTS / "model_metrics.json").exists() or not (MODELS / "delivery_risk.joblib").exists():
        st.info("Train the model with ./.venv/bin/python3 -m src.train_model")
    else:
        report = json.loads((REPORTS / "model_metrics.json").read_text())
        result = report["test"]
        row = st.columns(4)
        row[0].metric("Avg. precision", f"{result['average_precision']:.3f}", help="Average precision on the chronological holdout; summarizes precision across recall levels.")
        row[1].metric("Baseline AP", f"{report['baseline_test']['average_precision']:.3f}", help="Prior-only baseline average precision on the same holdout.")
        row[2].metric("Late recall", f"{result['recall']:.1%}", help="Share of actually late holdout orders flagged by the model.")
        row[3].metric("Alert precision", f"{result['precision']:.1%}")
        st.write(f"Selected model: **{report['selected_model'].replace('_', ' ').title()}** · Validation-selected threshold: **{report['threshold']:.2f}**")
        st.caption(f"Train: {report['split_rows']['train']:,} · Validation: {report['split_rows']['validation']:,} · Holdout: {report['split_rows']['test']:,} orders. Holdout purchases begin {report['test_start'][:10]}.")
        cm = pd.DataFrame(result["confusion_matrix"], index=["Actually on time", "Actually late"], columns=["Predicted on time", "Predicted late"])
        st.dataframe(cm, width="stretch")
        st.markdown("**Try a hypothetical order**")
        st.caption("Use purchase-time information only. Scores from this historical model are uncalibrated and are for portfolio demonstration.")
        with st.form("prediction_form"):
            x, y, z = st.columns(3)
            with x:
                state_options = sorted(orders.customer_state.dropna().unique())
                customer_state = st.selectbox("Customer state", state_options, index=state_options.index("SP"))
                seller_options = sorted(orders.primary_seller_state.dropna().unique())
                seller_state = st.selectbox("Primary seller state", seller_options, index=seller_options.index("SP"))
                category_options = sorted(orders.primary_category.dropna().unique())
                category = st.selectbox("Primary product category", category_options, index=category_options.index("health_beauty"))
            with y:
                merchandise = st.number_input("Merchandise value (BRL)", min_value=0., max_value=100000., value=150., step=10.)
                freight = st.number_input("Freight value (BRL)", min_value=0., max_value=10000., value=20., step=1.)
                weight = st.number_input("Mean product weight (g)", min_value=0., max_value=100000., value=500., step=100.)
            with z:
                item_count = st.number_input("Number of items", min_value=1, max_value=100, value=1)
                seller_count = st.number_input("Number of sellers", min_value=1, max_value=100, value=1)
                promised_days = st.number_input("Promised calendar days after purchase", min_value=0, max_value=120, value=21)
            purchase_date = st.date_input("Hypothetical purchase date", value=date(2018, 7, 1), key="prediction_date")
            hour = st.slider("Purchase hour", 0, 23, 12)
            submitted = st.form_submit_button("Estimate delivery risk")
        if submitted:
            if seller_count > item_count:
                st.error("Number of sellers cannot exceed number of items.")
            else:
                features = pd.DataFrame([dict(merchandise_value=merchandise, freight_value=freight, item_count=item_count,
                    seller_count=seller_count, mean_product_weight_g=weight, promised_days=promised_days,
                    purchase_weekday=purchase_date.weekday(), purchase_hour=hour, purchase_month_number=purchase_date.month,
                    customer_state=customer_state, primary_seller_state=seller_state, primary_category=category)])
                bundle = load_model()
                risk = float(bundle["model"].predict_proba(features[bundle["features"]])[0, 1])
                st.metric("Historical model risk score", f"{risk:.3f}")
                st.info("Flagged for review" if risk >= bundle["threshold"] else "Below the model's review threshold")
                st.caption("A lower score does not guarantee on-time delivery. Inputs outside the historical range can be unreliable.")
        with st.expander("Experiment details and limitations"):
            st.json({"features": report["features"], "validation_experiments": report["validation_experiments"], "limitations": report["limitations"]})

with quality:
    st.subheader("From source files to a trusted order table")
    st.code("9 source CSVs → validation → PostgreSQL tables → one-row-per-order mart → SQL + ML", language=None)
    if (REPORTS / "data_quality.json").exists():
        quality_report = json.loads((REPORTS / "data_quality.json").read_text())
        st.success(f"Latest successful build: {quality_report['completed_at_utc']} · {quality_report['order_mart_rows']:,} orders")
        table_counts = pd.DataFrame([{"table": name, "source_rows": info["source_rows"], "loaded_rows": info["loaded_rows"], "exact_duplicate_rows": info["exact_duplicate_rows"]}
                                     for name, info in quality_report["tables"].items()])
        st.dataframe(table_counts, hide_index=True, width="stretch")
        st.caption("Geolocation observations are averaged per ZIP prefix. Exact duplicate rows are removed from other sources; reviews retain their own row-level key.")
        st.markdown("**Missing delivery dates by order status**")
        missing = pd.DataFrame(list(quality_report["missing_dates_by_status"].items()), columns=["Order status", "Missing customer delivery date"])
        st.dataframe(missing, hide_index=True, width="stretch")
        with st.expander("Full validation report, source checksums and missing values"):
            st.json(quality_report)
    st.markdown("**Pipeline safeguards:** unique keys, relationship checks, valid numeric and date parsing, nonnegative amounts, database foreign keys and a transactional full refresh.")
    st.caption("The pipeline is a repeatable local batch job. Scheduling instructions are included in the README; no recurring task is enabled automatically.")
