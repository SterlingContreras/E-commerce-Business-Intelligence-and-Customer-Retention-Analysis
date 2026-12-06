-- QUERY 1: Seller Delivery Performance

SELECT
    s.seller_id,
    s.seller_city,
    s.seller_state,

    COUNT(DISTINCT o.order_id) AS delivered_orders,

    COUNT(DISTINCT o.order_id) FILTER (
        WHERE o.delivered_late = TRUE
    ) AS late_orders,

    ROUND(
        100.0 * COUNT(DISTINCT o.order_id) FILTER (
            WHERE o.delivered_late = TRUE
        ) / NULLIF(COUNT(DISTINCT o.order_id), 0),
        2
    ) AS late_delivery_percentage,

    ROUND(
        AVG(o.actual_delivery_days)::numeric,
        2
    ) AS average_delivery_days,

    ROUND(
        AVG(o.average_review_score)::numeric,
        2
    ) AS average_review_score

FROM analytics.order_item_detail d

JOIN analytics.order_summary o
    ON d.order_id = o.order_id

JOIN analytics.sellers s
    ON d.seller_id = s.seller_id

WHERE o.order_status = 'delivered'

GROUP BY
    s.seller_id,
    s.seller_city,
    s.seller_state

HAVING COUNT(DISTINCT o.order_id) >= 50

ORDER BY late_delivery_percentage DESC;
-- QUERY 2: Seller Performance by Location

WITH seller_orders AS (
    SELECT DISTINCT
        d.seller_id,
        d.order_id,
        d.seller_city,
        d.seller_state,
        o.delivered_late,
        o.actual_delivery_days,
        o.average_review_score
    FROM analytics.order_item_detail d
    JOIN analytics.order_summary o
        ON d.order_id = o.order_id
    WHERE o.order_status = 'delivered'
)

SELECT
    seller_city,
    seller_state,
    COUNT(*) AS seller_order_combinations,

    COUNT(*) FILTER (
        WHERE delivered_late = TRUE
    ) AS late_orders,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE delivered_late = TRUE
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS late_delivery_percentage,

    ROUND(AVG(actual_delivery_days)::numeric, 2)
        AS average_delivery_days,

    ROUND(AVG(average_review_score)::numeric, 2)
        AS average_review_score

FROM seller_orders

GROUP BY seller_city, seller_state

HAVING COUNT(*) >= 50

ORDER BY late_delivery_percentage DESC;
-- QUERY 3: Seller-to-Customer State Delivery Performance

WITH seller_orders AS (
    SELECT DISTINCT
        d.seller_id,
        d.order_id,
        d.seller_state,
        c.customer_state,
        o.delivered_late,
        o.actual_delivery_days,
        o.average_review_score
    FROM analytics.order_item_detail d

    JOIN analytics.order_summary o
        ON d.order_id = o.order_id

    JOIN analytics.customers c
        ON o.customer_id = c.customer_id

    WHERE o.order_status = 'delivered'
)

SELECT
    seller_state,
    customer_state,

    COUNT(*) AS seller_order_combinations,

    COUNT(*) FILTER (
        WHERE delivered_late = TRUE
    ) AS late_orders,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE delivered_late = TRUE
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS late_delivery_percentage,

    ROUND(AVG(actual_delivery_days)::numeric, 2)
        AS average_delivery_days,

    ROUND(AVG(average_review_score)::numeric, 2)
        AS average_review_score

FROM seller_orders

GROUP BY seller_state, customer_state

HAVING COUNT(*) >= 50

ORDER BY late_delivery_percentage DESC;