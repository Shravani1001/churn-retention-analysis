"""Fixed settings for the default (full) dataset. Everything here is documented in docs/data_dictionary.md."""
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "churn.duckdb"
SQL_DIR = ROOT / "sql"
OUT_DIR = ROOT / "reports" / "outputs"
FIG_DIR = ROOT / "reports" / "figures"
MODEL_DIR = ROOT / "reports" / "model"

SEED = 42
N_ACCOUNTS = 9_200
SIGNUP_START = date(2024, 1, 1)
AS_OF = date(2025, 12, 15)          # data extract date: December 2025 is an incomplete month

PLANS = {"basic": 9.99, "standard": 15.99, "premium": 24.99}
CHANNELS = ["organic", "paid_search", "referral", "partner_promo"]
REASONS = ["price", "not_using", "switched_competitor", "technical_issues", "other", "payment_failed"]
PROMO_MONTHS = 3                    # promo accounts pay 50% for tenure months 0, 1, 2
PROMO_DISCOUNT = 0.5


def month_start(d: date) -> date:
    return date(d.year, d.month, 1)


def add_months(d: date, k: int) -> date:
    y, m = divmod(d.year * 12 + (d.month - 1) + k, 12)
    return date(y, m + 1, 1)


def last_complete_month(as_of: date) -> date:
    """First day of the last calendar month that ended on or before as_of."""
    nxt = add_months(month_start(as_of), 1)
    if (nxt - as_of).days == 1:      # as_of is the last day of its month
        return month_start(as_of)
    return add_months(month_start(as_of), -1)
