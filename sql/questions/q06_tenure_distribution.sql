-- Q6. Tenure distribution: churned accounts (tenure month at cancellation) vs still-active accounts
--     (completed months so far, right-censored). Fully observed months only.
-- Grain: one row per (status, tenure bucket).
WITH p AS (SELECT last_complete_month AS lcm FROM params),
last_row AS (
    SELECT m.account_id, max(m.tenure_month) AS tenure_month,
           bool_or(m.cancel_requested) AS churned
    FROM account_months m, p WHERE m.month <= p.lcm GROUP BY m.account_id
),
b AS (
    SELECT CASE WHEN churned THEN 'churned' ELSE 'active_censored' END AS status,
           CASE WHEN tenure_month <= 2 THEN '0-2' WHEN tenure_month <= 5 THEN '3-5'
                WHEN tenure_month <= 11 THEN '6-11' ELSE '12+' END AS tenure_bucket,
           CASE WHEN tenure_month <= 2 THEN 1 WHEN tenure_month <= 5 THEN 2
                WHEN tenure_month <= 11 THEN 3 ELSE 4 END AS bucket_order,
           tenure_month
    FROM last_row
)
SELECT status, tenure_bucket, count(*) AS accounts,
       round(count(*) / sum(count(*)) OVER (PARTITION BY status), 4) AS share,
       round(median(tenure_month), 1) AS median_tenure_in_bucket
FROM b GROUP BY status, tenure_bucket, bucket_order
ORDER BY status, bucket_order;
