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
