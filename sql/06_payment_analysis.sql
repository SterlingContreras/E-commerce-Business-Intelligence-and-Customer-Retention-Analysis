-- QUERY 1: Payment Method Distribution

SELECT
    payment_type,

    COUNT(*) AS payment_records,

    COUNT(DISTINCT order_id) AS unique_orders,

    ROUND(SUM(payment_value)::numeric, 2)
        AS total_payment_value,

    ROUND(AVG(payment_value)::numeric, 2)
        AS average_payment_value,

    ROUND(AVG(payment_installments)::numeric, 2)
        AS average_installments,

    ROUND(
        100.0 * SUM(payment_value)
        / SUM(SUM(payment_value)) OVER (),
        2
    ) AS payment_value_percentage

FROM analytics.payments

GROUP BY payment_type

ORDER BY total_payment_value DESC;
