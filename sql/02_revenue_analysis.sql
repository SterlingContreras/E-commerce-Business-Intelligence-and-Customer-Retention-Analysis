
-- ============================================================
-- OLIST E-COMMERCE ANALYTICS
-- File: 02_revenue_analysis.sql
-- Purpose: Analyze marketplace revenue, product categories,
--          monthly sales trends, and average order value.
--
-- Revenue definitions:
--   Merchandise Revenue = Product prices, excluding freight.
--   Order Value = Merchandise Revenue + Freight Revenue.
--
-- Unless otherwise stated, analysis uses delivered orders.
-- ============================================================


-- ============================================================
-- 1. OVERALL REVENUE KPIs
-- ============================================================

-- Measures total marketplace sales, order volume,
-- average order value, and freight revenue.

SELECT
    COUNT(*) AS delivered_orders,

    COUNT(DISTINCT customer_unique_id) AS unique_customers,

    SUM(item_count) AS total_items_sold,

    ROUND(
        SUM(merchandise_revenue),
        2
    ) AS total_merchandise_revenue,

    ROUND(
        SUM(freight_revenue),
        2
    ) AS total_freight_revenue,

    ROUND(
        SUM(order_item_total),
        2
    ) AS total_order_value,

    ROUND(
        AVG(order_item_total),
        2
    ) AS average_order_value,

    ROUND(
        AVG(merchandise_revenue),
        2
    ) AS average_merchandise_value

FROM analytics.order_summary

WHERE order_status = 'delivered';


-- ============================================================
-- 2. REVENUE BY PRODUCT CATEGORY
-- ============================================================

-- Identifies the categories generating the most
-- merchandise revenue.
--
-- Revenue excludes freight charges.
-- Each row represents an individual order item.

SELECT
    COALESCE(
        product_category_name_english,
        'Unknown'
    ) AS product_category,

    COUNT(*) AS items_sold,

    COUNT(DISTINCT order_id) AS orders,

    COUNT(DISTINCT product_id) AS unique_products,

    ROUND(
        SUM(item_price),
        2
    ) AS merchandise_revenue,

    ROUND(
        AVG(item_price),
        2
    ) AS average_item_price,

    ROUND(
        100.0 * SUM(item_price)
        / SUM(SUM(item_price)) OVER (),
        2
    ) AS revenue_percentage

FROM analytics.order_item_detail

WHERE order_status = 'delivered'

GROUP BY product_category_name_english

ORDER BY merchandise_revenue DESC;


-- ============================================================
-- 3. TOP 15 PRODUCT CATEGORIES
-- ============================================================

-- Provides a concise ranking of the marketplace's
-- highest-revenue product categories.

SELECT
    COALESCE(
        product_category_name_english,
        'Unknown'
    ) AS product_category,

    COUNT(*) AS items_sold,

    ROUND(
        SUM(item_price),
        2
    ) AS merchandise_revenue,

    ROUND(
        AVG(item_price),
        2
    ) AS average_item_price

FROM analytics.order_item_detail

WHERE order_status = 'delivered'

GROUP BY product_category_name_english

ORDER BY merchandise_revenue DESC

LIMIT 15;


-- ============================================================
-- 4. MONTHLY REVENUE TRENDS
-- ============================================================

-- Tracks monthly merchandise revenue, order volume,
-- and average order value.
--
-- Purchase month is used rather than delivery month.

SELECT
    DATE_TRUNC(
        'month',
        purchase_timestamp
    )::date AS sales_month,

    COUNT(*) AS delivered_orders,

    SUM(item_count) AS items_sold,

    ROUND(
        SUM(merchandise_revenue),
        2
    ) AS merchandise_revenue,

    ROUND(
        SUM(freight_revenue),
        2
    ) AS freight_revenue,

    ROUND(
        SUM(order_item_total),
        2
    ) AS total_order_value,

    ROUND(
        AVG(order_item_total),
        2
    ) AS average_order_value

FROM analytics.order_summary

WHERE order_status = 'delivered'

GROUP BY DATE_TRUNC(
    'month',
    purchase_timestamp
)

ORDER BY sales_month;


-- ============================================================
-- 5. REVENUE BY CUSTOMER STATE
-- ============================================================

-- Examines the geographic distribution of marketplace
-- merchandise revenue and customer purchasing activity.

SELECT
    c.customer_state,

    COUNT(*) AS delivered_orders,

    COUNT(DISTINCT o.customer_unique_id)
        AS unique_customers,

    ROUND(
        SUM(o.merchandise_revenue),
        2
    ) AS merchandise_revenue,

    ROUND(
        AVG(o.order_item_total),
        2
    ) AS average_order_value,

    ROUND(
        100.0 * SUM(o.merchandise_revenue)
        / SUM(SUM(o.merchandise_revenue)) OVER (),
        2
    ) AS revenue_percentage

FROM analytics.order_summary o

JOIN analytics.customers c
    ON o.customer_id = c.customer_id

WHERE o.order_status = 'delivered'

GROUP BY c.customer_state

ORDER BY merchandise_revenue DESC;


-- ============================================================
-- END OF REVENUE ANALYSIS
-- ============================================================
