-- Q5. Stated cancellation reasons by plan (cancellations in fully observed months).
-- Grain: one row per (plan, reason). share = reason count / all cancellations on that plan.
-- Reasons are self-reported at cancellation (one per account); they describe what customers said, not proven causes.
WITH p AS (SELECT last_complete_month AS lcm FROM params),
c AS (
    SELECT a.plan, c.reason, c.churn_type
    FROM cancellations c JOIN accounts a USING (account_id), p
    WHERE date_trunc('month', c.cancel_date)::DATE <= p.lcm
)
SELECT plan, reason, any_value(churn_type) AS churn_type, count(*) AS cancellations,
       round(count(*) / sum(count(*)) OVER (PARTITION BY plan), 4) AS share_of_plan
FROM c
GROUP BY plan, reason
ORDER BY plan, cancellations DESC;
