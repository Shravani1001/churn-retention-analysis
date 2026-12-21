-- Q1. Acquisition-cohort retention matrix.
-- Grain: one row per (cohort_month, month_offset).
-- Cohort = calendar month of signup_date. Retained into offset k = account has an active row in month cohort+k
--   (i.e. did not cancel in offsets 0..k-1; the cancellation month itself still counts as active/paid).
-- Right-censoring: only offsets whose calendar month is fully observed (<= last_complete_month) are shown;
--   cohorts that start in the incomplete as-of month are excluded. Offsets with zero retained still appear (0).
WITH p AS (SELECT last_complete_month AS lcm FROM params),
sizes AS (
    SELECT cohort_month, count(*) AS cohort_size
    FROM v_accounts, p WHERE cohort_month <= p.lcm GROUP BY cohort_month
),
grid AS (
    SELECT cohort_month, cohort_size, unnest(range(0, datediff('month', cohort_month, p.lcm) + 1)) AS month_offset
    FROM sizes, p
),
act AS (
    SELECT a.cohort_month, m.tenure_month AS month_offset, count(*) AS retained
    FROM account_months m JOIN v_accounts a USING (account_id), p
    WHERE m.month <= p.lcm
    GROUP BY 1, 2
)
SELECT g.cohort_month, g.cohort_size, g.month_offset::INTEGER AS month_offset,
       coalesce(a.retained, 0) AS retained,
       round(coalesce(a.retained, 0) / g.cohort_size, 4) AS retention_rate
FROM grid g LEFT JOIN act a USING (cohort_month, month_offset)
ORDER BY g.cohort_month, month_offset;
