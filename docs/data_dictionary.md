# Data dictionary and metric definitions

Source: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), 2016–2018; CC BY-NC-SA 4.0. Dataset authors: Olist and contributors. Data is downloaded separately; source CSVs are excluded from Git. Derived dataset exports remain subject to the source license. This is an educational portfolio demonstration.

## Source tables

| Table | Grain | Important fields |
| --- | --- | --- |
| orders | One order | order_id, customer_id, status, purchase/approval/carrier/customer/estimated dates |
| customers | One order-specific customer ID | customer_unique_id identifies repeat people; city, state, ZIP prefix |
| products | One product | category, weight, dimensions, photo count |
| sellers | One seller | seller_id, city, state, ZIP prefix |
| order_items | One item sequence in an order | product, seller, price, freight, shipping deadline |
| order_payments | One payment sequence in an order | payment type, installments, payment_value |
| order_reviews | One source review record, after exact deduplication | review score, optional comments and review dates |
| category_translation | One Portuguese category name | English category name |
| geolocation | One ZIP prefix after aggregation | Mean latitude and longitude |

The source spellings `product_name_lenght` and `product_description_lenght` are preserved for traceability.

## Order mart

| Field | Definition |
| --- | --- |
| merchandise_value | Sum of item prices within the order; excludes freight |
| freight_value | Sum of item-level freight charges |
| payment_value | Sum of recorded order payments; not interchangeable with merchandise sales |
| item_count / seller_count | Number of items / distinct sellers in an order |
| primary_category | Category of highest-value item, tie broken by item sequence |
| primary_seller_state | Seller state of that same item |
| mean_product_weight_g | Mean recorded weight across ordered items; missing weights omitted |
| review_score | Mean across an order's available review records |
| delivery_days | Fractional elapsed days from purchase to customer delivery |
| promised_days | Calendar days from purchase date to estimated delivery date |
| is_late | 1 if delivered on a calendar day after the promised date, 0 if on/before; missing for unresolved/undelivered orders or unknown dates |
| purchase_month | YYYY-MM string, used for monthly grouping |

## Dashboard metrics

- Orders: all selected orders, across statuses.
- Delivered merchandise sales: sum of merchandise_value where status is delivered. Historical gross merchandise value, not company net revenue or profit.
- Average delivered order value: mean merchandise_value across delivered orders with recorded items.
- Late rate: sum of is_late divided by count of nonmissing is_late, among delivered orders. Missing outcomes are excluded and their count is visible.
- State/category/date filters select complete orders. Date is purchase date, inclusive. Primary-category filtering selects orders by their highest-value item's category; the category chart then allocates each selected delivered item's price to its actual category.
- Repeat-buyer rate in SQL: buyers with more than one delivered order divided by distinct customer_unique_id values in delivered orders.

No exchange-rate conversion, inflation adjustment, causal claim, refund reconciliation or live data feed is included.
