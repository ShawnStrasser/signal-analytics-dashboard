"""
Holiday periods, for the note at the top of the daily report.

Copy of the calendar in signal-analytics-snowflake/analytics_setup.py (holiday_periods / holiday_match), where
anomalies on these days are scored against a forecast raised by last year's holiday pattern. Keep them in sync.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import List, Optional, Tuple

# Report anomalies cover the day before the report date
ANOMALY_LAG_DAYS = 1


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    """n-th weekday (Mon=0) of a month; n=-1 for the last one."""
    if n > 0:
        first = date(year, month, 1)
        return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))
    last = date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)
    return last - timedelta(days=(last.weekday() - weekday) % 7)


def holiday_periods(year: int) -> List[Tuple[str, date, int, int]]:
    """(name, anchor day, first offset, last offset) for the holiday periods anchored in year."""

    def fixed(name: str, anchor: date) -> Tuple[str, date, int, int]:
        # Also covers the observed day (Friday for a Saturday holiday, Monday for a Sunday one)
        weekday = anchor.weekday()
        return (name, anchor, -1 if weekday == 5 else 0, 1 if weekday == 6 else 0)

    return [
        ("MLK Day weekend", _nth_weekday(year, 1, 0, 3), -3, 0),
        ("Presidents Day weekend", _nth_weekday(year, 2, 0, 3), -3, 0),
        ("Memorial Day weekend", _nth_weekday(year, 5, 0, -1), -3, 0),
        fixed("Juneteenth", date(year, 6, 19)),
        ("Independence Day", date(year, 7, 4), -1, 1),
        ("Labor Day weekend", _nth_weekday(year, 9, 0, 1), -3, 0),
        fixed("Veterans Day", date(year, 11, 11)),
        ("Thanksgiving", _nth_weekday(year, 11, 3, 4), -1, 3),
        ("Christmas and New Year", date(year, 12, 25), -2, 8),
    ]


def holiday_match(day: date) -> Optional[Tuple[str, date]]:
    """(holiday name, matching day last year) when day is in a holiday period, else None."""
    for year in (day.year, day.year - 1):
        for (name, anchor, first, last), (_, anchor_ly, _, _) in zip(holiday_periods(year), holiday_periods(year - 1)):
            offset = (day - anchor).days
            if first <= offset <= last:
                return name, anchor_ly + timedelta(days=offset)
    return None


def report_notes(report_date: date) -> List[str]:
    """Note for the report when its anomaly day falls in a holiday period."""
    day = report_date - timedelta(days=ANOMALY_LAG_DAYS)
    match = holiday_match(day)
    if match is None:
        return []
    name, _ = match
    return [
        f"{name}: anomalies from {day.strftime('%b')} {day.day} are compared against last year's holiday "
        "traffic, but some may still be holiday-related."
    ]
