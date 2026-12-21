-- Feature table for the logistic baseline. One row per account-month m that is not the cancellation month
-- and whose following month m+1 is fully observed. Label = cancellation requested in month m+1.
-- Every feature is known at the end of month m. Nothing is derived from the cancellation record
-- (no cancel date, no reason, no cancel-month activity), so the label cannot leak into the features.
WITH p AS (SELECT last_complete_month AS lcm FROM params),
base AS (
    SELECT m.account_id, m.month, m.tenure_month, m.logins, m.support_tickets,
           lag(m.logins) OVER w AS logins_prev,
           lag(m.support_tickets) OVER w AS tickets_prev,
           lead(m.cancel_requested) OVER w AS cancels_next
    FROM account_months m
    WINDOW w AS (PARTITION BY m.account_id ORDER BY m.month)
)
SELECT b.account_id, b.month, (b.month + INTERVAL 1 MONTH)::DATE AS label_month,
       a.plan, a.channel, a.promo_first_3m::INTEGER AS promo,
       (a.promo_first_3m AND b.tenure_month = 2)::INTEGER AS promo_ends_next_month,
       b.tenure_month, b.logins,
       b.logins - coalesce(b.logins_prev, b.logins) AS logins_change,
       b.support_tickets + coalesce(b.tickets_prev, 0) AS tickets_last_2m,
       b.cancels_next::INTEGER AS churn_next_month
FROM base b JOIN accounts a USING (account_id), p
WHERE b.cancels_next IS NOT NULL AND (b.month + INTERVAL 1 MONTH)::DATE <= p.lcm
ORDER BY b.month, b.account_id;
