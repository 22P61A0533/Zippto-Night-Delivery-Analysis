
-- ZIPPTO NIGHT DELIVERY ANALYSIS
-- M3: BUSINESS QUESTIONS AND SQL QUERIES

-- Q1. Total delivered orders after cleaning

SELECT COUNT(*) AS total_delivered_orders
FROM clean_delivered_orders;


-- Q2. Net GMV by city since launch

SELECT
    d.city,
    SUM(d.gmv) + COALESCE(SUM(r.refund_gmv), 0) AS net_gmv
FROM clean_delivered_orders d
LEFT JOIN (
    SELECT
        original_order_id,
        SUM(gmv) AS refund_gmv
    FROM (
        SELECT
            REPLACE(order_id, '-R', '') AS original_order_id,
            gmv
        FROM clean_refunds
    )
    GROUP BY original_order_id
) r
    ON d.order_id = r.original_order_id
WHERE d.created_at_ist >= '2026-09-28'
  AND d.created_at_ist < '2026-11-23'
GROUP BY d.city
ORDER BY net_gmv DESC;


-- Q3. Night share of delivered orders since launch

SELECT
    100.0 * SUM(
        CASE
            WHEN CAST(strftime('%H', created_at_ist) AS INTEGER)
                 BETWEEN 0 AND 3 THEN 1
            ELSE 0
        END
    ) / COUNT(*) AS night_order_share
FROM clean_delivered_orders
WHERE created_at_ist >= '2026-09-28'
  AND created_at_ist < '2026-11-23';


-- Q4. Night and day average order value

SELECT
    CASE
        WHEN CAST(strftime('%H', created_at_ist) AS INTEGER)
             BETWEEN 0 AND 3 THEN 'Night'
        ELSE 'Day'
    END AS period,
    AVG(gmv) AS average_order_value
FROM clean_delivered_orders
WHERE created_at_ist >= '2026-09-28'
  AND created_at_ist < '2026-11-23'
GROUP BY period;


-- Q5. Night and day on-time delivery percentage

SELECT
    CASE
        WHEN CAST(strftime('%H', created_at_ist) AS INTEGER)
             BETWEEN 0 AND 3 THEN 'Night'
        ELSE 'Day'
    END AS period,
    100.0 * SUM(
        CASE
            WHEN delivered_minutes <= promised_minutes THEN 1
            ELSE 0
        END
    ) / COUNT(*) AS on_time_percentage
FROM clean_delivered_orders
WHERE created_at_ist >= '2026-09-28'
  AND created_at_ist < '2026-11-23'
GROUP BY period;


-- Q6. Contribution margin per order: night and day
-- Uses the existing unit economics output table.

SELECT
    period,
    SUM(total_contribution_margin) /
        SUM(delivered_orders) AS contribution_margin_per_order
FROM night_vs_day_profitability
GROUP BY period;


-- Q7. City with the most negative night contribution margin

SELECT
    city,
    contribution_margin_per_order
FROM unit_economics_by_city_hour
WHERE hour_band = 'Night'
ORDER BY contribution_margin_per_order ASC
LIMIT 1;


-- Q8. Night repeat customer rate

WITH night_customer_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM clean_delivered_orders
    WHERE created_at_ist >= '2026-09-28'
      AND created_at_ist < '2026-11-23'
      AND CAST(strftime('%H', created_at_ist) AS INTEGER)
          BETWEEN 0 AND 3
    GROUP BY customer_id
)
SELECT
    100.0 * SUM(
        CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END
    ) / COUNT(*) AS night_repeat_rate
FROM night_customer_orders;


-- Q9. Refund rate: night and day
-- Refunds are classified using the original order's timestamp.

WITH order_periods AS (
    SELECT
        order_id,
        gmv,
        CASE
            WHEN CAST(strftime('%H', created_at_ist) AS INTEGER)
                 BETWEEN 0 AND 3 THEN 'Night'
            ELSE 'Day'
        END AS period
    FROM clean_delivered_orders
    WHERE created_at_ist >= '2026-09-28'
      AND created_at_ist < '2026-11-23'
),
refund_totals AS (
    SELECT
        REPLACE(order_id, '-R', '') AS original_order_id,
        SUM(ABS(gmv)) AS refunded_gmv
    FROM clean_refunds
    GROUP BY REPLACE(order_id, '-R', '')
)
SELECT
    o.period,
    100.0 * COALESCE(SUM(r.refunded_gmv), 0) /
        SUM(o.gmv) AS refund_rate
FROM order_periods o
LEFT JOIN refund_totals r
    ON o.order_id = r.original_order_id
GROUP BY o.period;


-- Q10. Duplicate order rows removed

SELECT
    COUNT(*) AS duplicate_rows_removed
FROM (
    SELECT order_id
    FROM raw_orders
    GROUP BY order_id
    HAVING COUNT(*) > 1
);


-- Q11. Raw rows with UTC timestamps

SELECT
    COUNT(*) AS utc_timestamp_rows
FROM raw_orders
WHERE LOWER(source_system) = 'legacy_pos';


-- Q12. Night orders per assigned user by experiment group

WITH night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count
    FROM clean_delivered_orders
    WHERE created_at_ist >= '2026-09-28'
      AND created_at_ist < '2026-11-23'
      AND CAST(strftime('%H', created_at_ist) AS INTEGER)
          BETWEEN 0 AND 3
    GROUP BY customer_id
)
SELECT
    a.experiment_group,
    COUNT(DISTINCT a.customer_id) AS assigned_users,
    COALESCE(SUM(n.night_order_count), 0) AS night_orders,
    1.0 * COALESCE(SUM(n.night_order_count), 0) /
        COUNT(DISTINCT a.customer_id) AS night_orders_per_user
FROM experiment_assignment a
LEFT JOIN night_orders n
    ON a.customer_id = n.customer_id
GROUP BY a.experiment_group;
