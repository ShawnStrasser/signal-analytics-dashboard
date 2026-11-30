from datetime import date

from services import holidays, report_service


def test_holiday_periods_2026():
    periods = {name: (anchor, first, last) for name, anchor, first, last in holidays.holiday_periods(2026)}
    assert periods["Thanksgiving"][0] == date(2026, 11, 26)
    assert periods["Memorial Day weekend"][0] == date(2026, 5, 25)
    assert periods["Labor Day weekend"][0] == date(2026, 9, 7)
    assert periods["MLK Day weekend"][0] == date(2026, 1, 19)
    assert periods["Presidents Day weekend"][0] == date(2026, 2, 16)


def test_holiday_match_keeps_offset_from_holiday():
    assert holidays.holiday_match(date(2026, 11, 27)) == ("Thanksgiving", date(2025, 11, 28))  # Black Friday
    assert holidays.holiday_match(date(2026, 11, 24)) is None
    assert holidays.holiday_match(date(2026, 11, 30)) is None
    assert holidays.holiday_match(date(2027, 1, 1)) == ("Christmas and New Year", date(2026, 1, 1))
    assert holidays.holiday_match(date(2027, 1, 3)) is None


def test_weekend_fixed_holiday_includes_observed_day():
    # Juneteenth 2027 is a Saturday, observed Friday 6/18
    assert holidays.holiday_match(date(2027, 6, 18))[0] == "Juneteenth"
    # Veterans Day 2029 is a Sunday, observed Monday 11/12
    assert holidays.holiday_match(date(2029, 11, 12))[0] == "Veterans Day"


def test_report_note_uses_anomaly_day():
    notes = holidays.report_notes(date(2026, 11, 28))  # anomalies from Nov 27
    assert len(notes) == 1
    assert notes[0].startswith("Thanksgiving: anomalies from Nov 27")
    assert holidays.report_notes(date(2026, 11, 25)) == []  # Nov 24 isn't a holiday


def test_email_shows_holiday_note():
    html = report_service.build_email_html({}, [], report_date=date(2026, 11, 28),
                                           holiday_notes=["Thanksgiving: anomalies from Nov 27 ..."])
    assert "Holiday period" in html
    assert "Thanksgiving: anomalies from Nov 27" in html
    assert "Holiday period" not in report_service.build_email_html({}, [], report_date=date(2026, 11, 28))


def test_anomaly_severity_uses_full_day_and_min_samples(monkeypatch):
    class _Session:
        def __init__(self):
            self.queries = []

        def sql(self, query):
            self.queries.append(query)
            return self

        def collect(self):
            return []

    session = _Session()
    monkeypatch.setattr(report_service, "handle_auth_error_retry", lambda fn: fn())
    monkeypatch.setattr(report_service, "get_snowflake_session", lambda retry=True, max_retries=2: session)
    report_service.fetch_monitoring_anomaly_rows(
        {"start_date": "2026-11-27", "end_date": "2026-11-27"}, report_date=date(2026, 11, 28)
    )
    query = session.queries[0]
    assert "a.ANOMALY_SAMPLES::FLOAT / 60.0" in query
    assert "a.TOTAL_SAMPLES >= 45" in query
