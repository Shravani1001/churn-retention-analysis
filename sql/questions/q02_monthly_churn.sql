-- Q2. Monthly logo churn rate and MRR, fully observed calendar months only.
-- Grain: one row per calendar month.
-- Denominator: accounts active at the START of the month (tenure_month > 0, i.e. signed up in an earlier month).
-- Numerator: those accounts that requested cancellation during the month.
-- Accounts that sign up and cancel within the same month are reported separately (same_month_churn), not in the rate.
WITH p AS (SELECT last_complete_month AS lcm FROM params)
SELECT month,
       count(*) FILTER (WHERE tenure_month > 0)                          AS active_at_start,
       count(*) FILTER (WHERE tenure_month = 0)                          AS new_accounts,
       count(*) FILTER (WHERE tenure_month > 0 AND cancel_requested)     AS churned_from_start,
       count(*) FILTER (WHERE tenure_month = 0 AND cancel_requested)     AS same_month_churn,
       round(count(*) FILTER (WHERE tenure_month > 0 AND cancel_requested)
             / nullif(count(*) FILTER (WHERE tenure_month > 0), 0), 4)  AS churn_rate,
       sum(mrr)::DECIMAL(12,2)                                           AS mrr
FROM account_months, p
WHERE month <= p.lcm
GROUP BY month
ORDER BY month;
