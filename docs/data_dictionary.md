# Data dictionary (ALL RECORDS SIMULATED, seed 42)
Observation window: signups 2024-01-01 to 2025-12-15 (extract date `AS_OF`). December 2025 is an incomplete month and is excluded from every metric.

| Table | Grain | Columns |
|---|---|---|
| accounts | 1 row per account (9,200) | account_id, signup_date, plan (basic 9.99 / standard 15.99 / premium 24.99), monthly_price, channel (organic, paid_search, referral, partner_promo), promo_first_3m |
| account_months | 1 row per account per calendar month from signup month to cancel month (76,583) | account_id, month (1st of month), tenure_month (0 = signup month), mrr, logins, support_tickets, cancel_requested |
| cancellations | 1 row per cancelled account | account_id, cancel_date, reason, churn_type (voluntary / involuntary) |

## Metric definitions
- **Cohort**: signup calendar month. **Active in month**: has an account_months row (billed that month, including the cancel month).
- **Churn**: cancellation request. **Monthly churn rate**: cancels / accounts active at month start (tenure_month > 0).
- **Retention at offset k**: cohort share with a row at tenure_month = k. **Hazard(j)**: cancels at tenure j / at risk at tenure j. **Survival**: product of (1 - hazard).
- **Right-censoring**: accounts not cancelled by the last complete month stay in the risk set until their last observed month, then drop out; unobserved cells are blank, never counted as churn.
- Wilson 95% interval on retention proportions.

## Planted structure in the generator (so findings can be checked against truth)
Basic plan hazard x1.25, premium x0.75; hazard falls with tenure; promo accounts (partner_promo channel plus 20% of paid_search) pay 50% for tenure months 0-2 and their hazard is x2.8 at month 3; a hidden engagement score lowers churn and raises logins; 0.6% involuntary (failed payment) hazard per month; reasons are drawn from distributions skewed toward price at the promo cliff.
