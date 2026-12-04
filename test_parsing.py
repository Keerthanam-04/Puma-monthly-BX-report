import datetime as dt
from puma_report.parsing import to_minutes, to_number, wmean, is_hash_name


def test_to_minutes():
    assert to_minutes(dt.time(1, 54, 31)) == 114 + 31 / 60
    assert to_minutes("658.3min") == 658.3
    assert to_minutes("--") is None
    assert to_minutes(76.32) == 76.32


def test_to_number():
    assert to_number("₱1,482,367") == 1482367
    assert to_number("PHP300880.13") == 300880.13
    assert to_number("-") is None
    assert to_number(None) is None


def test_wmean():
    assert wmean([10, None, 20], [1, 5, 3]) == (10 * 1 + 20 * 3) / 4


def test_hash_name():
    assert is_hash_name("1a8b69bafd6376c5885d678a35a9a587")
    assert not is_hash_name("PUMA Caracal")
