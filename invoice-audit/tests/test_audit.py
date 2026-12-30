from decimal import Decimal

import pandas as pd

from src.audit_raw_invoices import mismatches, missing_percentages, money, unreadable_numbers


def test_missing_percentages():
    df = pd.DataFrame({"x": ["1", None, None, "2"]})
    assert missing_percentages(df) == {"x": 50.0}


def test_unreadable_numbers_ignores_missing():
    assert unreadable_numbers(pd.Series(["5", "abc", None])) == 1


def test_money_rounds_half_up():
    assert money(Decimal("2.345")) == Decimal("2.35")


def test_mismatches_uses_tolerance():
    result = mismatches(["10.01", "10.02", None], ["5", "5", "5"], ["2", "2", "2"],
                        lambda a, b: a * b, Decimal("0.01"))
    assert result == {"checked": 2, "failed": 1, "skipped_missing_input": 1}