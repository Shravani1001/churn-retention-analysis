-- Q4. Retention into month 3, 6 and 12 by plan, channel and promo flag, with sample size and 95% Wilson interval.
-- Grain: one row per (segment, value, month_offset).
-- Eligible denominator: accounts whose cohort_month + k is fully observed (no right-censoring at k).
-- Interval: Wilson score, z = 1.96. Overlapping intervals mean the difference is not established by this data.
WITH p AS (SELECT last_complete_month AS lcm FROM params),
ks AS (SELECT unnest([3, 6, 12]) AS k),
elig AS (
    SELECT a.account_id, a.plan, a.channel,
           CASE WHEN a.promo_first_3m THEN 'promo' ELSE 'no_promo' END AS promo,
           ks.k, (m.account_id IS NOT NULL) AS retained
    FROM v_accounts a CROSS JOIN ks CROSS JOIN p
    LEFT JOIN account_months m
           ON m.account_id = a.account_id AND m.tenure_month = ks.k
    WHERE (a.cohort_month + to_months(ks.k))::DATE <= p.lcm
),
seg AS (
    SELECT 'plan' AS segment, plan AS value, k, retained FROM elig
    UNION ALL SELECT 'channel', channel, k, retained FROM elig
    UNION ALL SELECT 'promo', promo, k, retained FROM elig
),
agg AS (
    SELECT segment, value, k AS month_offset, count(*) AS n_eligible,
           count(*) FILTER (WHERE retained) AS n_retained,
           count(*) FILTER (WHERE retained) / count(*) AS p_hat
    FROM seg GROUP BY ALL
)
SELECT segment, value, month_offset, n_eligible, n_retained, round(p_hat, 4) AS retention_rate,
       round((p_hat + 1.96^2 / (2 * n_eligible)
              - 1.96 * sqrt(p_hat * (1 - p_hat) / n_eligible + 1.96^2 / (4 * n_eligible^2)))
             / (1 + 1.96^2 / n_eligible), 4) AS ci_low,
       round((p_hat + 1.96^2 / (2 * n_eligible)
              + 1.96 * sqrt(p_hat * (1 - p_hat) / n_eligible + 1.96^2 / (4 * n_eligible^2)))
             / (1 + 1.96^2 / n_eligible), 4) AS ci_high
FROM agg
ORDER BY segment, value, month_offset;
