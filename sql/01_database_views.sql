
-- ============================================================
-- OLIST E-COMMERCE ANALYTICS
-- File: 01_database_views.sql
-- Purpose: Create the analytical views used throughout the
--          project.
--
-- Prerequisite:
--   The nine cleaned tables must already exist in the
--   PostgreSQL schema named "clean".
--
-- Execution:
--   Run this script against the olist_analytics database.
-- ============================================================

CREATE SCHEMA IF NOT EXISTS analytics;


-- ============================================================
-- 1. BASE ANALYTICAL VIEWS
-- ============================================================

-- 1.1 Customers
CREATE OR REPLACE VIEW analytics.customers AS
SELECT
    customer_id,
    customer_unique_id,
    customer_zip_code_prefix,
    customer_city,
    customer_state
FROM clean.customers_clean;


-- 1.2 Orders
-- Convert text date columns into PostgreSQL timestamps.
CREATE OR REPLACE VIEW analytics.orders AS
SELECT
    order_id,
    customer_id,
    order_status,
    NULLIF(order_purchase_timestamp, '')::timestamp
        AS purchase_timestamp,
    NULLIF(order_approved_at, '')::timestamp
        AS approved_timestamp,
    NULLIF(order_delivered_carrier_date, '')::timestamp
        AS carrier_delivery_timestamp,
    NULLIF(order_delivered_customer_date, '')::timestamp
        AS customer_delivery_timestamp,
    NULLIF(order_estimated_delivery_date, '')::timestamp
        AS estimated_delivery_timestamp,
    actual_delivery_days,
    estimated_delivery_days,
    delivery_delay_days,
    delivered_late
FROM clean.orders_clean;


-- 1.3 Order Items
-- Convert monetary values to fixed-precision numeric types.
CREATE OR REPLACE VIEW analytics.order_items AS
SELECT
    order_id,
    order_item_id,
    product_id,
    seller_id,
    NULLIF(shipping_limit_date, '')::timestamp
        AS shipping_limit_timestamp,
    price::numeric(12,2) AS item_price,
    freight_value::numeric(12,2) AS freight_value
FROM clean.order_items_clean;


-- 1.4 Payments
CREATE OR REPLACE VIEW analytics.payments AS
SELECT
    order_id,
    payment_sequential,
    payment_type,
    payment_installments,
    payment_value::numeric(12,2) AS payment_value
FROM clean.payments_clean;


-- 1.5 Products
CREATE OR REPLACE VIEW analytics.products AS
SELECT
    product_id,
    product_category_name,
    product_category_name_english,
    product_name_length,
    product_description_length,
    product_photos_qty,
    product_weight_g,
    product_length_cm,
    product_height_cm,
    product_width_cm
FROM clean.products_clean;


-- 1.6 Sellers
CREATE OR REPLACE VIEW analytics.sellers AS
SELECT
    seller_id,
    seller_zip_code_prefix,
    seller_city,
    seller_state
FROM clean.sellers_clean;


-- 1.7 Reviews
CREATE OR REPLACE VIEW analytics.reviews AS
SELECT
    review_id,
    order_id,
    review_score,
    review_comment_title,
    review_comment_message,
    NULLIF(review_creation_date, '')::timestamp
        AS review_creation_timestamp,
    NULLIF(review_answer_timestamp, '')::timestamp
        AS review_answer_timestamp
FROM clean.reviews_clean;


-- ============================================================
-- 2. COMBINED ANALYTICAL VIEWS
-- ============================================================

-- 2.1 Order Item Detail
-- Combines individual order items with customer, product,
-- seller, and order information.
CREATE OR REPLACE VIEW analytics.order_item_detail AS
SELECT
    oi.order_id,
    oi.order_item_id,
    o.customer_id,
    c.customer_unique_id,
    o.purchase_timestamp,
    o.order_status,
    oi.product_id,
    p.product_category_name_english,
    oi.seller_id,
    s.seller_city,
    s.seller_state,
    oi.item_price,
    oi.freight_value,
    (oi.item_price + oi.freight_value) AS item_total,
    o.actual_delivery_days,
    o.estimated_delivery_days,
    o.delivery_delay_days,
    o.delivered_late
FROM analytics.order_items oi
JOIN analytics.orders o
    ON oi.order_id = o.order_id
JOIN analytics.customers c
    ON o.customer_id = c.customer_id
LEFT JOIN analytics.products p
    ON oi.product_id = p.product_id
LEFT JOIN analytics.sellers s
    ON oi.seller_id = s.seller_id;


-- 2.2 Order Summary
-- Aggregate items, payments, and reviews separately before
-- joining to prevent one-to-many join fanout.
CREATE OR REPLACE VIEW analytics.order_summary AS
WITH item_totals AS (
    SELECT
        order_id,
        COUNT(*) AS item_count,
        SUM(item_price) AS merchandise_revenue,
        SUM(freight_value) AS freight_revenue,
        SUM(item_price + freight_value) AS order_item_total
    FROM analytics.order_items
    GROUP BY order_id
),
payment_totals AS (
    SELECT
        order_id,
        SUM(payment_value) AS total_payment,
        COUNT(*) AS payment_count
    FROM analytics.payments
    GROUP BY order_id
),
review_totals AS (
    SELECT
        order_id,
        AVG(review_score)::numeric(4,2)
            AS average_review_score,
        COUNT(*) AS review_count
    FROM analytics.reviews
    GROUP BY order_id
)
SELECT
    o.order_id,
    o.customer_id,
    c.customer_unique_id,
    o.order_status,
    o.purchase_timestamp,
    o.customer_delivery_timestamp,
    o.estimated_delivery_timestamp,
    o.actual_delivery_days,
    o.estimated_delivery_days,
    o.delivery_delay_days,
    o.delivered_late,
    COALESCE(i.item_count, 0::bigint) AS item_count,
    COALESCE(i.merchandise_revenue, 0::numeric)
        AS merchandise_revenue,
    COALESCE(i.freight_revenue, 0::numeric)
        AS freight_revenue,
    COALESCE(i.order_item_total, 0::numeric)
        AS order_item_total,
    COALESCE(p.total_payment, 0::numeric) AS total_payment,
    COALESCE(p.payment_count, 0::bigint) AS payment_count,
    r.average_review_score,
    COALESCE(r.review_count, 0::bigint) AS review_count
FROM analytics.orders o
JOIN analytics.customers c
    ON o.customer_id = c.customer_id
LEFT JOIN item_totals i
    ON o.order_id = i.order_id
LEFT JOIN payment_totals p
    ON o.order_id = p.order_id
LEFT JOIN review_totals r
    ON o.order_id = r.order_id;


-- ============================================================
-- 3. CUSTOMER COHORT ANALYSIS
-- ============================================================

-- 3.1 Customer Cohort Activity
-- Identifies each customer's first delivered purchase month
-- and their subsequent monthly purchasing activity.
CREATE OR REPLACE VIEW analytics.customer_cohort_activity AS
WITH customer_first_purchase AS (
    SELECT
        customer_unique_id,
        DATE_TRUNC(
            'month',
            MIN(purchase_timestamp)
        )::date AS cohort_month
    FROM analytics.order_summary
    WHERE order_status = 'delivered'
    GROUP BY customer_unique_id
),
monthly_customer_activity AS (
    SELECT DISTINCT
        customer_unique_id,
        DATE_TRUNC(
            'month',
            purchase_timestamp
        )::date AS activity_month
    FROM analytics.order_summary
    WHERE order_status = 'delivered'
),
cohort_activity AS (
    SELECT
        f.cohort_month,
        a.activity_month,
        a.customer_unique_id,
        (
            (
                EXTRACT(YEAR FROM a.activity_month) * 12
                + EXTRACT(MONTH FROM a.activity_month)
            )
            -
            (
                EXTRACT(YEAR FROM f.cohort_month) * 12
                + EXTRACT(MONTH FROM f.cohort_month)
            )
        ) AS month_number
    FROM monthly_customer_activity a
    JOIN customer_first_purchase f
        ON a.customer_unique_id = f.customer_unique_id
    WHERE a.activity_month >= f.cohort_month
)
SELECT
    cohort_month,
    activity_month,
    month_number,
    COUNT(DISTINCT customer_unique_id) AS active_customers
FROM cohort_activity
GROUP BY
    cohort_month,
    activity_month,
    month_number;


-- 3.2 Customer Cohort Retention
-- Creates a complete cohort-month grid, including months
-- with zero returning customers.
CREATE OR REPLACE VIEW analytics.customer_cohort_retention AS
WITH customer_first_purchase AS (
    SELECT
        customer_unique_id,
        DATE_TRUNC(
            'month',
            MIN(purchase_timestamp)
        )::date AS cohort_month
    FROM analytics.order_summary
    WHERE order_status = 'delivered'
    GROUP BY customer_unique_id
),
cohort_sizes AS (
    SELECT
        cohort_month,
        COUNT(*) AS cohort_size
    FROM customer_first_purchase
    GROUP BY cohort_month
),
monthly_activity AS (
    SELECT DISTINCT
        customer_unique_id,
        DATE_TRUNC(
            'month',
            purchase_timestamp
        )::date AS activity_month
    FROM analytics.order_summary
    WHERE order_status = 'delivered'
),
cohort_activity AS (
    SELECT
        f.cohort_month,
        a.activity_month,
        (
            (
                EXTRACT(YEAR FROM a.activity_month)
                - EXTRACT(YEAR FROM f.cohort_month)
            ) * 12
            + EXTRACT(MONTH FROM a.activity_month)
            - EXTRACT(MONTH FROM f.cohort_month)
        )::integer AS month_number,
        COUNT(DISTINCT a.customer_unique_id)
            AS active_customers
    FROM customer_first_purchase f
    JOIN monthly_activity a
        ON f.customer_unique_id = a.customer_unique_id
    GROUP BY
        f.cohort_month,
        a.activity_month
),
dataset_end AS (
    SELECT
        DATE_TRUNC(
            'month',
            MAX(purchase_timestamp)
        )::date AS last_month
    FROM analytics.order_summary
    WHERE order_status = 'delivered'
),
cohort_grid AS (
    SELECT
        c.cohort_month,
        c.cohort_size,
        gs.month_number,
        (
            c.cohort_month
            + MAKE_INTERVAL(months => gs.month_number)
        )::date AS activity_month
    FROM cohort_sizes c
    CROSS JOIN dataset_end d
    CROSS JOIN LATERAL GENERATE_SERIES(
        0,
        (
            (
                EXTRACT(YEAR FROM d.last_month)
                - EXTRACT(YEAR FROM c.cohort_month)
            ) * 12
            + EXTRACT(MONTH FROM d.last_month)
            - EXTRACT(MONTH FROM c.cohort_month)
        )::integer
    ) AS gs(month_number)
)
SELECT
    g.cohort_month,
    g.activity_month,
    g.month_number,
    g.cohort_size,
    COALESCE(a.active_customers, 0::bigint)
        AS active_customers,
    ROUND(
        (
            100.0 * COALESCE(a.active_customers, 0::bigint)
        ) / NULLIF(g.cohort_size, 0),
        2
    ) AS retention_percentage
FROM cohort_grid g
LEFT JOIN cohort_activity a
    ON g.cohort_month = a.cohort_month
    AND g.activity_month = a.activity_month;


-- ============================================================
-- 4. CUSTOMER RFM ANALYSIS
-- ============================================================

-- 4.1 Customer RFM Metrics
-- Recency: days since last delivered purchase.
-- Frequency: number of delivered orders.
-- Monetary: total merchandise revenue.
CREATE OR REPLACE VIEW analytics.customer_rfm AS
WITH customer_metrics AS (
    SELECT
        customer_unique_id,
        MAX(purchase_timestamp)::date AS last_purchase_date,
        COUNT(DISTINCT order_id) AS frequency,
        SUM(merchandise_revenue) AS monetary
    FROM analytics.order_summary
    WHERE order_status = 'delivered'
    GROUP BY customer_unique_id
),
reference_date AS (
    SELECT
        MAX(purchase_timestamp)::date AS analysis_date
    FROM analytics.order_summary
    WHERE order_status = 'delivered'
)
SELECT
    c.customer_unique_id,
    r.analysis_date,
    c.last_purchase_date,
    (r.analysis_date - c.last_purchase_date) AS recency_days,
    c.frequency,
    ROUND(c.monetary, 2) AS monetary
FROM customer_metrics c
CROSS JOIN reference_date r;


-- 4.2 Customer RFM Scores
-- Recency and monetary scores use quintiles.
-- Frequency uses explicit thresholds because the dataset
-- contains a very large concentration of one-time buyers.
CREATE OR REPLACE VIEW analytics.customer_rfm_scores AS
SELECT
    customer_unique_id,
    analysis_date,
    last_purchase_date,
    recency_days,
    frequency,
    monetary,

    NTILE(5) OVER (
        ORDER BY recency_days DESC
    ) AS r_score,

    CASE
        WHEN frequency = 1 THEN 1
        WHEN frequency = 2 THEN 2
        WHEN frequency BETWEEN 3 AND 4 THEN 3
        WHEN frequency BETWEEN 5 AND 6 THEN 4
        WHEN frequency >= 7 THEN 5
        ELSE NULL
    END AS f_score,

    NTILE(5) OVER (
        ORDER BY monetary
    ) AS m_score

FROM analytics.customer_rfm;


-- 4.3 Customer Segments
-- Assigns business-oriented labels using RFM scores.
CREATE OR REPLACE VIEW analytics.customer_segments AS
SELECT
    customer_unique_id,
    analysis_date,
    last_purchase_date,
    recency_days,
    frequency,
    monetary,
    r_score,
    f_score,
    m_score,
    CONCAT(r_score, f_score, m_score) AS rfm_score,

    CASE
        WHEN r_score >= 4
            AND f_score >= 4
            AND m_score >= 4
            THEN 'Champions'

        WHEN r_score >= 3
            AND f_score >= 3
            AND m_score >= 3
            THEN 'Loyal Customers'

        WHEN r_score >= 4
            AND f_score = 1
            THEN 'Recent Customers'

        WHEN r_score <= 2
            AND f_score >= 2
            THEN 'At Risk'

        WHEN r_score <= 2
            AND f_score = 1
            AND m_score >= 4
            THEN 'Cannot Lose Them'

        WHEN r_score <= 2
            AND f_score = 1
            THEN 'Lost Customers'

        ELSE 'Potential Loyalists'
    END AS customer_segment

FROM analytics.customer_rfm_scores;


-- ============================================================
-- END OF ANALYTICAL VIEW DEFINITIONS
-- ============================================================
