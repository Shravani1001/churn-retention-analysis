-- ChurnLab schema (DuckDB). All data is synthetic.
CREATE TABLE params (
    as_of               DATE NOT NULL,
    last_complete_month DATE NOT NULL          -- first day of the last fully observed calendar month
);
CREATE TABLE accounts (
    account_id     VARCHAR PRIMARY KEY,
    signup_date    DATE NOT NULL,
    plan           VARCHAR NOT NULL CHECK (plan IN ('basic', 'standard', 'premium')),
    monthly_price  DECIMAL(6,2) NOT NULL CHECK (monthly_price > 0),
    channel        VARCHAR NOT NULL CHECK (channel IN ('organic', 'paid_search', 'referral', 'partner_promo')),
    promo_first_3m BOOLEAN NOT NULL
);
-- one row per account per calendar month in which the account is active (signup month .. cancel month)
CREATE TABLE account_months (
    account_id       VARCHAR NOT NULL REFERENCES accounts (account_id),
    month            DATE NOT NULL,
    tenure_month     INTEGER NOT NULL CHECK (tenure_month >= 0),
    mrr              DECIMAL(6,2) NOT NULL CHECK (mrr >= 0),
    logins           INTEGER NOT NULL CHECK (logins >= 0),
    support_tickets  INTEGER NOT NULL CHECK (support_tickets >= 0),
    cancel_requested BOOLEAN NOT NULL,
    PRIMARY KEY (account_id, month)
);
CREATE TABLE cancellations (
    account_id  VARCHAR PRIMARY KEY REFERENCES accounts (account_id),
    cancel_date DATE NOT NULL,
    reason      VARCHAR NOT NULL,
    churn_type  VARCHAR NOT NULL CHECK (churn_type IN ('voluntary', 'involuntary'))
);
-- convenience view: cohort month for every account
CREATE VIEW v_accounts AS
SELECT a.*, date_trunc('month', a.signup_date)::DATE AS cohort_month FROM accounts a;
