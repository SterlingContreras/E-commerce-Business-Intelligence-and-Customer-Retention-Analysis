-- QUERY 1: Overall Delivery Performance

SELECT
    CASE
        WHEN delivered_late = TRUE THEN 'Late'
        WHEN delivered_late = FALSE THEN 'On Time'
        ELSE 'Unknown'
    END AS delivery_status,
    COUNT(*) AS delivered_orders,
    ROUND(
        100.0 * COUNT(*) / SUM(COUNT(*)) OVER (),
        2
    ) AS order_percentage,
    ROUND(AVG(actual_delivery_days)::numeric, 2)
        AS average_delivery_days,
    ROUND(AVG(delivery_delay_days)::numeric, 2)
        AS average_delay_days,
    ROUND(AVG(average_review_score)::numeric, 2)
        AS average_review_score,
    COUNT(average_review_score) AS reviewed_orders
FROM analytics.order_summary
WHERE order_status = 'delivered'
GROUP BY
    CASE
        WHEN delivered_late = TRUE THEN 'Late'
        WHEN delivered_late = FALSE THEN 'On Time'
        ELSE 'Unknown'
    END
ORDER BY delivered_orders DESC;

-- QUERY 2: Delivery Status and Review Satisfaction

SELECT
    CASE
        WHEN delivered_late = TRUE THEN 'Late'
        WHEN delivered_late = FALSE THEN 'On Time'
        ELSE 'Unknown'
    END AS delivery_status,

    COUNT(*) AS reviewed_orders,

    COUNT(*) FILTER (
        WHERE average_review_score <= 2
    ) AS low_review_orders,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE average_review_score <= 2
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS low_review_percentage,

    COUNT(*) FILTER (
        WHERE average_review_score = 5
    ) AS five_star_orders,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE average_review_score = 5
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS five_star_percentage

FROM analytics.order_summary
WHERE order_status = 'delivered'
  AND average_review_score IS NOT NULL

GROUP BY
    CASE
        WHEN delivered_late = TRUE THEN 'Late'
        WHEN delivered_late = FALSE THEN 'On Time'
        ELSE 'Unknown'
    END

ORDER BY reviewed_orders DESC;
-- QUERY 3: Delivery Performance by Customer State

SELECT
    c.customer_state,

    COUNT(*) AS delivered_orders,

    COUNT(*) FILTER (
        WHERE o.delivered_late = TRUE
    ) AS late_orders,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE o.delivered_late = TRUE
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS late_delivery_percentage,

    ROUND(
        AVG(o.actual_delivery_days)::numeric,
        2
    ) AS average_delivery_days,

    ROUND(
        AVG(o.average_review_score)::numeric,
        2
    ) AS average_review_score,

    ROUND(
        AVG(o.average_review_score) FILTER (
            WHERE o.delivered_late = TRUE
        )::numeric,
        2
    ) AS average_late_order_review

FROM analytics.order_summary o

JOIN analytics.customers c
    ON o.customer_id = c.customer_id

WHERE o.order_status = 'delivered'
  AND o.delivered_late IS NOT NULL

GROUP BY c.customer_state

HAVING COUNT(*) >= 100

ORDER BY late_delivery_percentage DESC;
-- QUERY 4: Delivery Time by Fulfillment Stage

SELECT
    CASE
        WHEN delivered_late = TRUE THEN 'Late'
        WHEN delivered_late = FALSE THEN 'On Time'
        ELSE 'Unknown'
    END AS delivery_status,

    COUNT(*) AS delivered_orders,

    ROUND(
        AVG(
            EXTRACT(EPOCH FROM (
                carrier_delivery_timestamp - approved_timestamp
            )) / 86400
        )::numeric,
        2
    ) AS approval_to_carrier_days,

    ROUND(
        AVG(
            EXTRACT(EPOCH FROM (
                customer_delivery_timestamp - carrier_delivery_timestamp
            )) / 86400
        )::numeric,
        2
    ) AS carrier_to_customer_days,

    ROUND(
        AVG(
            EXTRACT(EPOCH FROM (
                customer_delivery_timestamp - approved_timestamp
            )) / 86400
        )::numeric,
        2
    ) AS approval_to_delivery_days

FROM analytics.orders

WHERE order_status = 'delivered'

GROUP BY
    CASE
        WHEN delivered_late = TRUE THEN 'Late'
        WHEN delivered_late = FALSE THEN 'On Time'
        ELSE 'Unknown'
    END

ORDER BY delivered_orders DESC;
-- QUERY 5: Estimated vs. Actual Delivery Time

SELECT
    CASE
        WHEN delivered_late = TRUE THEN 'Late'
        WHEN delivered_late = FALSE THEN 'On Time'
        ELSE 'Unknown'
    END AS delivery_status,

    COUNT(*) AS delivered_orders,

    ROUND(AVG(estimated_delivery_days)::numeric, 2)
        AS average_estimated_days,

    ROUND(AVG(actual_delivery_days)::numeric, 2)
        AS average_actual_days,

    ROUND(AVG(delivery_delay_days)::numeric, 2)
        AS average_delivery_delay

FROM analytics.orders

WHERE order_status = 'delivered'

GROUP BY
    CASE
        WHEN delivered_late = TRUE THEN 'Late'
        WHEN delivered_late = FALSE THEN 'On Time'
        ELSE 'Unknown'
    END

ORDER BY delivered_orders DESC;