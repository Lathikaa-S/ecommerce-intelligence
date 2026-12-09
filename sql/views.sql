CREATE VIEW commerce.monthly_sales AS
SELECT purchase_month,
       COUNT(*) AS delivered_orders,
       SUM(merchandise_value) AS merchandise_sales,
       SUM(payment_value) AS recorded_payments,
       SUM(merchandise_value) / NULLIF(COUNT(merchandise_value), 0) AS average_order_value,
       100.0 * SUM(is_late) / NULLIF(COUNT(is_late), 0) AS late_delivery_pct
FROM commerce.order_mart
WHERE order_status = 'delivered'
GROUP BY purchase_month;

CREATE VIEW commerce.category_sales AS
SELECT COALESCE(tr.product_category_name_english, p.product_category_name, 'unknown') AS category,
       COUNT(DISTINCT i.order_id) AS orders,
       COUNT(*) AS items,
       SUM(i.price) AS merchandise_sales
FROM commerce.order_items i
JOIN commerce.orders o ON o.order_id = i.order_id
JOIN commerce.products p ON p.product_id = i.product_id
LEFT JOIN commerce.category_translation tr ON tr.product_category_name = p.product_category_name
WHERE o.order_status = 'delivered'
GROUP BY COALESCE(tr.product_category_name_english, p.product_category_name, 'unknown');
