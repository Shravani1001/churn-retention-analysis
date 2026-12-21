-- Q7. Association between this month's logins and cancelling NEXT month (descriptive, not causal).
-- Grain: one row per logins quartile.
-- Rows: account-months m that are not the cancellation month and where month m+1 is fully observed.
-- Label: the account requests cancellation in month m+1. Quartiles are computed over all eligible rows.
WITH p AS (SELECT last_complete_month AS lcm FROM params),
nxt AS (
    SELECT m.account_id, m.month, m.logins,
           lead(m.cancel_requested) OVER (PARTITION BY m.account_id ORDER BY m.month) AS cancels_next
    FROM account_months m
),
rows AS (
    SELECT n.*, ntile(4) OVER (ORDER BY n.logins, n.account_id, n.month) AS logins_quartile
    FROM nxt n, p
    WHERE n.cancels_next IS NOT NULL AND (n.month + INTERVAL 1 MONTH)::DATE <= p.lcm
)
SELECT logins_quartile, min(logins) AS min_logins, max(logins) AS max_logins, count(*) AS account_months,
       count(*) FILTER (WHERE cancels_next) AS cancelled_next_month,
       round(count(*) FILTER (WHERE cancels_next) / count(*), 4) AS next_month_churn_rate
FROM rows GROUP BY logins_quartile ORDER BY logins_quartile;
