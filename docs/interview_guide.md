# Explain this project in an interview

## 30-second introduction

“I built an e-commerce analytics and delivery-risk platform using Olist's historical Brazilian marketplace data. I validated and loaded nine CSV sources into PostgreSQL, built a one-row-per-order analytical table, and created an interactive Streamlit dashboard. I also compared two classification models using chronological validation and an untouched later holdout to estimate late-delivery risk from purchase-time inputs.”

## Data analyst discussion

Explain the difference between merchandise sales and payments; show the monthly/category SQL views and exported findings. Demonstrate filters and late-rate denominators. Explain why a high delay rate in a small state sample needs caution, and why partial months can create misleading growth comparisons.

## Data engineer discussion

Walk through `src/pipeline.py`, independent aggregation before joins, source checksums, validation failures, primary/foreign keys, transactional publication and idempotent full refreshes. Show that rerunning does not increase order counts. Explain that this implementation is a local batch system, not a production streaming platform.

## Data scientist discussion

Walk through feature timing, calendar-day labels, training-only preprocessing, chronological splits and label availability at cutoffs. Compare average precision with the baseline and discuss false positives and missed late orders using the confusion matrix. Explain that historical risk scores are not calibrated promises and that unresolved/canceled orders are outside the model population.

## Questions to practice

1. Why does joining items directly to payments inflate revenue?
2. Why use customer_unique_id for repeat buyers?
3. Why is classification accuracy misleading when most deliveries are on time?
4. Why exclude actual delivery dates and reviews from features?
5. How would you add incremental ingestion, schema evolution, monitoring and a scheduler?
6. What would you measure in a pilot before using this to contact customers?
7. Why can a historical holdout still have label/censoring bias?

## Ownership and claims

This project was built with coding-assistant help. Review each module and reproduce the results yourself before presenting it. Use measured counts and metrics from the reports. Do not claim deployed production infrastructure, real users, saved costs, employment experience, commercial impact or skills you cannot explain. Tailor the same project to the job by highlighting the relevant work.
