from datetime import date

import pytest

from apps.core.utils.dates import claim_period, month_range, timesheet_close_date


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        (date(2026, 10, 1), (date(2026, 10, 1), date(2026, 10, 31))),
        (date(2026, 10, 17), (date(2026, 10, 1), date(2026, 10, 31))),
        (date(2026, 2, 14), (date(2026, 2, 1), date(2026, 2, 28))),
        (date(2028, 2, 1), (date(2028, 2, 1), date(2028, 2, 29))),
        (date(2100, 2, 1), (date(2100, 2, 1), date(2100, 2, 28))),
    ],
)
def test_month_range(day, expected):
    assert month_range(day) == expected


def test_claim_period_october_2026():
    assert claim_period(date(2026, 10, 1)) == (date(2026, 9, 16), date(2026, 10, 15))


def test_claim_period_crosses_new_year():
    assert claim_period(date(2027, 1, 1)) == (date(2026, 12, 16), date(2027, 1, 15))


def test_timesheet_close_date_september_2026():
    assert timesheet_close_date(date(2026, 9, 1)) == date(2026, 10, 7)


def test_timesheet_close_date_december_rolls_into_next_year():
    assert timesheet_close_date(date(2026, 12, 1)) == date(2027, 1, 7)


def test_timesheet_close_day_comes_from_settings(settings):
    settings.TIMESHEET_CLOSE_DAY = 10
    assert timesheet_close_date(date(2026, 9, 1)) == date(2026, 10, 10)