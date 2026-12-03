import calendar
from datetime import date, timedelta

from django.conf import settings


def month_range(day: date) -> tuple[date, date]:
    """First and last day of the calendar month containing `day`."""
    first = day.replace(day=1)
    last = first.replace(day=calendar.monthrange(first.year, first.month)[1])
    return first, last


def claim_period(month: date) -> tuple[date, date]:
    """Travel claim period for `month`: the 16th of the previous month to the 15th."""
    first = month.replace(day=1)
    previous_month = first - timedelta(days=1)
    return previous_month.replace(day=16), first.replace(day=15)


def timesheet_close_date(month: date) -> date:
    """Approval deadline for `month`'s timesheet: TIMESHEET_CLOSE_DAY of the next month."""
    _, last = month_range(month)
    return (last + timedelta(days=1)).replace(day=settings.TIMESHEET_CLOSE_DAY)