"""Validation catches missing, duplicate, invalid and inconsistent records; the generator is deterministic and big enough."""
import pandas as pd
import pytest

from churnlab import generate, validate


def frames(fixture_dir):
    f = validate.read_raw(fixture_dir)
    return f["accounts"].copy(), f["account_months"].copy(), f["cancellations"].copy()


def test_fixture_is_clean(fixture_dir):
    assert validate.validate_dir(fixture_dir) == []


def test_customer_month_uniqueness_enforced(fixture_dir):
    a, m, c = frames(fixture_dir)
    m = pd.concat([m, m.iloc[[0]]])
    assert any("duplicate (account_id, month)" in i for i in validate.validate_frames(a, m, c, "2025-04-15"))


def test_duplicate_account_missing_and_invalid(fixture_dir):
    a, m, c = frames(fixture_dir)
    assert any("duplicate account_id" in i for i in validate.validate_frames(pd.concat([a, a.iloc[[0]]]), m, c, "2025-04-15"))
    a2 = a.copy(); a2.loc[0, "plan"] = "gold"
    assert any("invalid plan" in i for i in validate.validate_frames(a2, m, c, "2025-04-15"))
    m2 = m.copy(); m2.loc[0, "logins"] = None
    assert any("missing" in i for i in validate.validate_frames(a, m2, c, "2025-04-15"))
    c2 = c.copy(); c2.loc[0, "reason"] = "because"
    assert any("invalid reason" in i for i in validate.validate_frames(a, m, c2, "2025-04-15"))


def test_gap_and_post_cancellation_activity_detected(fixture_dir):
    a, m, c = frames(fixture_dir)
    gap = m[~((m.account_id == "A1") & (m.tenure_month == 1))]
    assert any("gap" in i or "tenure" in i for i in validate.validate_frames(a, gap, c, "2025-04-15"))
    flag_missing = m.copy(); flag_missing.loc[flag_missing.account_id == "A2", "cancel_requested"] = 0
    assert any("do not match" in i for i in validate.validate_frames(a, flag_missing, c, "2025-04-15"))


@pytest.fixture(scope="module")
def full(tmp_path_factory):
    d = tmp_path_factory.mktemp("raw")
    counts = generate.generate(d)
    return d, counts


def test_full_dataset_size_and_validity(full):
    d, counts = full
    assert counts["accounts"] >= 8000
    assert validate.validate_dir(d) == []


def test_generator_is_deterministic(full, tmp_path):
    d, _ = full
    generate.generate(tmp_path)
    for name in ["accounts.csv", "account_months.csv", "cancellations.csv"]:
        assert (d / name).read_bytes() == (tmp_path / name).read_bytes()
