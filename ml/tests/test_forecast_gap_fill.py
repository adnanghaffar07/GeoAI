"""Weather gap-fill for Level 1 areas (Open-Meteo). No network, no database: fake session and connection."""

from __future__ import annotations

import json
from datetime import date

from forecasting import live


class Response:
    def __init__(self, data, status_code=200):
        self.data, self.status_code, self.text = data, status_code, json.dumps(data)

    def json(self):
        return self.data


class Session:
    def __init__(self, data):
        self.data, self.calls = data, []

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        return Response(self.data)


class Result:
    def __init__(self, row):
        self.row = row

    def fetchone(self):
        return self.row


class Conn:
    def __init__(self):
        self.statements = []

    def execute(self, query, params=None):
        self.statements.append((str(query), params))
        if "weather_stations" in str(query):
            return Result((36.01, -94.17))
        return Result(None)


def daily(days, hi, lo):
    return {"daily": {"time": days, "temperature_2m_max": [hi] * len(days), "temperature_2m_min": [lo] * len(days),
                      "precipitation_sum": [0.0] * len(days), "snowfall_sum": [0.5] * len(days)}}


def test_open_meteo_days_converts_snow_cm_to_mm():
    out = live.open_meteo_days(Session(daily(["2026-11-30"], 10.0, -1.0)), 36.0, -94.1, 3)
    assert out == {date(2026, 11, 30): (10.0, -1.0, 0.0, 5.0)}


def test_fill_adds_only_days_after_the_station_and_keeps_station_days(monkeypatch):
    rows = []
    monkeypatch.setattr(live.load, "copy_rows", lambda conn, table, cols, data: rows.extend(data))
    days = ["2026-11-21", "2026-11-22", "2026-11-23", "2026-11-30", "2026-12-01"]
    result = live.fill_weather_gap(Conn(), Session(daily(days, 8.0, -2.0)), {"S1": "2026-11-22"}, today=date(2026, 12, 1))
    assert [r[1] for r in rows] == [date(2026, 11, 23), date(2026, 11, 30)]  # not the station's own days, not today
    assert result["estimated_from"] == "2026-11-23" and result["estimated_through"] == "2026-11-30"
    assert "Open-Meteo" in result["estimated_source"]


def test_fill_does_nothing_when_up_to_date_or_too_old_or_unreachable(monkeypatch):
    monkeypatch.setattr(live.load, "copy_rows", lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not write")))
    today = date(2026, 12, 1)
    assert live.fill_weather_gap(Conn(), Session(daily([], 0, 0)), {"S1": "2026-11-30"}, today=today) == {}
    assert live.fill_weather_gap(Conn(), Session(daily([], 0, 0)), {"S1": "2026-01-01"}, today=today) == {}
    assert live.fill_weather_gap(Conn(), Session(daily([], 0, 0)), {"S1": None}, today=today) == {}

    class Broken(Session):
        def request(self, *a, **k):
            raise RuntimeError("offline")

    assert live.fill_weather_gap(Conn(), Broken({}), {"S1": "2026-11-22"}, today=today) == {}


class RoutedSession:
    """Answers by address: Open-Meteo and ACIS can each give data or be down."""

    def __init__(self, open_meteo=None, acis=None):
        self.open_meteo, self.acis, self.calls = open_meteo, acis, []

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        data = self.acis if "rcc-acis" in url else self.open_meteo
        if data is None:
            raise RuntimeError("offline")
        return Response(data)


def acis_payload(rows):
    return {"meta": {"name": "FAYETTEVILLE"}, "data": rows}


def test_acis_days_reads_text_values_trace_and_missing():
    payload = acis_payload([["2026-11-30", "10.0", "-1.0", "T", "0.5"], ["2026-12-01", "M", "2.0", "1.2", "M"]])
    session = RoutedSession(acis=payload)
    out = live.acis_days(session, "USW00003952", date(2026, 11, 30), date(2026, 12, 1))
    assert out[date(2026, 11, 30)] == (10.0, -1.0, 0.0, 5.0)
    assert out[date(2026, 12, 1)] == (None, 2.0, 1.2, None)
    method, url, kwargs = session.calls[0]
    assert method == "POST" and kwargs["json"]["sid"] == "USW00003952"


def test_acis_error_answer_is_raised():
    try:
        live.acis_days(RoutedSession(acis={"error": "bad sid"}), "X", date(2026, 11, 30), date(2026, 12, 1))
    except RuntimeError as err:
        assert "bad sid" in str(err)
    else:
        raise AssertionError("an ACIS error must be raised")


def test_fill_uses_open_meteo_when_acis_is_down(monkeypatch):
    rows = []
    monkeypatch.setattr(live.load, "copy_rows", lambda conn, table, cols, data: rows.extend(data))
    result = live.fill_weather_gap(Conn(), RoutedSession(open_meteo=daily(["2026-11-23", "2026-11-24"], 9.0, 1.0), acis=None), {"S1": "2026-11-22"}, today=date(2026, 11, 25))
    assert [r[1] for r in rows] == [date(2026, 11, 23), date(2026, 11, 24)]
    assert "Open-Meteo" in result["estimated_source"] and "ACIS" not in result["estimated_source"]


def test_fill_prefers_acis_and_tops_up_missing_days_from_open_meteo(monkeypatch):
    rows = []
    monkeypatch.setattr(live.load, "copy_rows", lambda conn, table, cols, data: rows.extend(data))
    acis = acis_payload([["2026-11-23", "7.0", "0.0", "0.0", "0.0"], ["2026-11-24", "M", "M", "M", "M"]])
    open_meteo = daily(["2026-11-23", "2026-11-24"], 9.0, 1.0)
    result = live.fill_weather_gap(Conn(), RoutedSession(open_meteo=open_meteo, acis=acis), {"S1": "2026-11-22"}, today=date(2026, 11, 25))
    by_day = {r[1]: r for r in rows}
    assert by_day[date(2026, 11, 23)][2] == 7.0  # ACIS wins for a day it has
    assert by_day[date(2026, 11, 24)][2] == 9.0  # the day ACIS lacks comes from Open-Meteo
    assert "Open-Meteo" in result["estimated_source"] and "ACIS" in result["estimated_source"]


def test_fill_does_nothing_when_both_sources_are_down(monkeypatch):
    monkeypatch.setattr(live.load, "copy_rows", lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not write")))
    assert live.fill_weather_gap(Conn(), RoutedSession(), {"S1": "2026-11-22"}, today=date(2026, 11, 25)) == {}
