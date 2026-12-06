
-- ============================================================
-- 03: CUSTOMER ANALYSIS
-- Olist E-Commerce Business Intelligence Project
-- ============================================================


-- QUERY 1: Customer Purchasing Overview
-- Measures customer count, order frequency, and revenue.

SELECT
    COUNT(*) AS total_customers,
    ROUND(AVG(frequency), 2) AS average_orders_per_customer,
    ROUND(AVG(monetary), 2) AS average_customer_revenue,
    ROUND(AVG(recency), 2) AS average_recency_days,
    SUM(frequency) AS total_delivered_orders,
    ROUND(SUM(monetary), 2) AS total_merchandise_revenue
FROM analytics.customer_rfm;


-- QUERY 2: Customer Purchase Frequency Distribution
-- Shows how many customers made one or more purchases.

SELECT
    frequency AS orders_per_customer,
    COUNT(*) AS customer_count,
    ROUND(
        100.0 * COUNT(*) / SUM(COUNT(*)) OVER (),
        2
    ) AS customer_percentage,
    ROUND(SUM(monetary), 2) AS total_customer_revenue,
    ROUND(AVG(monetary), 2) AS average_customer_revenue
FROM analytics.customer_rfm
GROUP BY frequency
ORDER BY frequency;


-- QUERY 3: Monthly Cohort Retention
-- Shows the percentage of each acquisition cohort
-- that returned in subsequent months.

SELECT
    cohort_month,
    month_number,
    cohort_size,
    active_customers,
    retention_percentage
FROM analytics.customer_cohort_retention
ORDER BY cohort_month, month_number;


-- QUERY 4: Customer Segment Distribution
-- Counts customers assigned to each RFM segment.
-- QUERY 4: Customer Segment Distribution

SELECT
    customer_segment,
    COUNT(*) AS customer_count,
    ROUND(
        100.0 * COUNT(*) / SUM(COUNT(*)) OVER (),
        2
    ) AS customer_percentage,
    ROUND(AVG(recency_days), 1) AS average_recency_days,
    ROUND(AVG(frequency), 2) AS average_order_frequency,
    ROUND(AVG(monetary), 2) AS average_customer_revenue
FROM analytics.customer_segments
GROUP BY customer_segment
ORDER BY customer_count DESC;


-- QUERY 5: Revenue by Customer Segment
-- Measures each segment's contribution to total revenue.

-- QUERY 5: Revenue by Customer Segment

SELECT
    customer_segment,
    COUNT(*) AS customer_count,
    ROUND(SUM(monetary), 2) AS total_merchandise_revenue,
    ROUND(AVG(monetary), 2) AS average_customer_revenue,
    ROUND(
        100.0 * SUM(monetary) / SUM(SUM(monetary)) OVER (),
        2
    ) AS revenue_percentage
FROM analytics.customer_segments
GROUP BY customer_segment
ORDER BY total_merchandise_revenue DESC;