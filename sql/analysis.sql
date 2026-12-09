-- Run with psql -d ecommerce_intelligence_portfolio -f sql/analysis.sql
-- Growth vs previous observed purchase month; gaps may span multiple calendar months.
-- Merchandise sales on delivered orders, grouped by purchase month.
SELECT *, ROUND(100.0 * (merchandise_sales / NULLIF(LAG(merchandise_sales) OVER (ORDER BY purchase_month), 0) - 1), 2) AS growth_pct
FROM commerce.monthly_sales ORDER BY purchase_month;

-- Actual item category sales: do not join payments to items before aggregating.
SELECT * FROM commerce.category_sales ORDER BY merchandise_sales DESC LIMIT 10;

-- State-level late rates; unknown labels are excluded from the denominator.
SELECT customer_state, COUNT(*) AS delivered_orders, COUNT(is_late) AS known_delivery_outcomes,
       ROUND(100.0 * SUM(is_late) / NULLIF(COUNT(is_late), 0), 2) AS late_pct
FROM commerce.order_mart WHERE order_status = 'delivered'
GROUP BY customer_state HAVING COUNT(is_late) >= 100 ORDER BY late_pct DESC;

-- Repeat customers: customer_unique_id identifies a person across orders.
WITH buyers AS (
 SELECT customer_unique_id, COUNT(*) AS orders FROM commerce.order_mart
 WHERE order_status = 'delivered' GROUP BY customer_unique_id
)
SELECT COUNT(*) AS buyers, SUM(CASE WHEN orders > 1 THEN 1 ELSE 0 END) AS repeat_buyers,
       ROUND(100.0 * SUM(CASE WHEN orders > 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS repeat_buyer_pct FROM buyers;

-- Review association, not proof that late delivery causes a low score.
SELECT is_late, COUNT(review_score) AS reviewed_orders, ROUND(AVG(review_score)::numeric, 2) AS mean_review
FROM commerce.order_mart WHERE order_status = 'delivered' AND is_late IS NOT NULL GROUP BY is_late;
