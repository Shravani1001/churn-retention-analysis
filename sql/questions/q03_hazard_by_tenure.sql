-- Q3. Discrete-time hazard by tenure month (life table), overall and by plan / promo flag.
-- Grain: one row per (segment, value, tenure_month).
-- at_risk(j) = accounts whose tenure month j is fully observed and who had not cancelled before j
--            = rows with tenure_month = j in a complete calendar month. hazard(j) = cancels in j / at_risk(j).
-- Survival S(k) = product over j < k of (1 - hazard(j)); computed in churnlab/survival.py.
-- Right-censored accounts simply stop contributing after their last fully observed month.
WITH p AS (SELECT last_complete_month AS lcm FROM params),
r AS (
    SELECT m.tenure_month, m.cancel_requested, a.plan,
           CASE WHEN a.promo_first_3m THEN 'promo' ELSE 'no_promo' END AS promo
    FROM account_months m JOIN accounts a USING (account_id), p
    WHERE m.month <= p.lcm
)
SELECT segment, value, tenure_month, count(*) AS at_risk,
       count(*) FILTER (WHERE cancel_requested) AS cancels,
       round(count(*) FILTER (WHERE cancel_requested) / count(*), 5) AS hazard
FROM (
    SELECT 'all' AS segment, 'all' AS value, tenure_month, cancel_requested FROM r
    UNION ALL SELECT 'plan', plan, tenure_month, cancel_requested FROM r
    UNION ALL SELECT 'promo', promo, tenure_month, cancel_requested FROM r
)
GROUP BY ALL
ORDER BY segment, value, tenure_month;
