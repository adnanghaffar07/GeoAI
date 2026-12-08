"""F4b: the forecasting work the app's background jobs call (design: forecasting-f4b-design.md section 2).

- `refresh_weather`: download each station's NOAA file again and replace its daily rows.
- `download_new_reports`: Chicago only: the 311 pothole reports newer than the newest one we have (same columns, no
  address; owner decision B-D3), added to the forecast database and matched to road sections.
- `weekly_levels`: Chicago only: the B1 model `forecast-chicago-0.2` ranks every section for one Monday; top 1% high,
  next 9% medium (F4-D2), with the main reasons. The raw value is returned only for the monthly check (never shown).
- `setup_project_area`: a project outside Chicago becomes its own Level 1 area (boundary = the project's survey area).
- `sections_in`: the road sections inside a project's boundary.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import psycopg
import yaml
from psycopg import sql

from forecasting import areas, load, settings
from forecasting.download import download_file, download_socrata_csv, sha256_file
from forecasting.f2_store import feature_names

HIGH_SHARE, TOP_SHARE = 0.01, 0.10  # F4-D2: high = top 1% each Monday, medium = the next 9%
MODEL_FILE, MODELS_JSON = "b1_logistic_v0.2.joblib", "f4a-models.json"


# ---------- weather ----------


def reload_weather(conn: psycopg.Connection, raw_dir: Path, src: dict[str, Any]) -> dict[str, str | None]:
    """Replace the daily rows of the area's stations from their raw files. Returns the last day per station."""
    weather = src["weather"]
    start = date.fromisoformat(str(weather["start_date"]))
    last: dict[str, str | None] = {}
    for station in weather["stations"]:
        rows = list(load.parse_ghcn_csv(raw_dir / f"weather_{station['id']}.csv", station["id"], start, Counter()))
        load.check_temperature_units(rows)
        conn.execute("DELETE FROM weather_daily WHERE station_id = %s", (station["id"],))
        load.copy_rows(conn, "weather_daily", ["station_id", "date", "tmax_c", "tmin_c", "prcp_mm", "snow_mm", "snwd_mm"], rows)
        known = [r[1] for r in rows if r[2] is not None and r[3] is not None]
        last[station["id"]] = str(max(known)) if known else None
    return last


OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_CREDIT = "Open-Meteo.com (CC BY 4.0)"
ACIS_URL = "https://data.rcc-acis.org/StnData"
ACIS_CREDIT = "NOAA Regional Climate Centers ACIS (preliminary station data)"
GAP_SOURCES = ("acis", "open_meteo")  # tried in this order (ACIS first: it is the same station and matched the station files to 0.2 C in the 8 Dec check); each one only fills the days the earlier ones did not give
MAX_FILL_DAYS = 90  # Open-Meteo's forecast service looks back at most 92 days
LOCAL_TZ = "America/Chicago"


def open_meteo_days(session, lat: float, lon: float, past_days: int) -> dict[date, tuple[float | None, ...]]:
    """Daily (high C, low C, rain mm, snow mm) from Open-Meteo for the last `past_days` days, up to yesterday and today."""
    from forecasting.download import request_with_retries

    response = request_with_retries(
        session,
        "GET",
        OPEN_METEO_URL,
        params={
            "latitude": round(lat, 4),
            "longitude": round(lon, 4),
            "past_days": past_days,
            "forecast_days": 1,
            "timezone": LOCAL_TZ,
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,snowfall_sum",
        },
    )
    daily = response.json()["daily"]
    out: dict[date, tuple[float | None, ...]] = {}
    for day, hi, lo, rain, snow in zip(
        daily["time"], daily["temperature_2m_max"], daily["temperature_2m_min"], daily["precipitation_sum"], daily["snowfall_sum"], strict=True
    ):
        out[date.fromisoformat(day)] = (hi, lo, rain, None if snow is None else snow * 10.0)  # snowfall is in cm
    return out


def _acis_number(value: Any) -> float | None:
    text = str(value).strip()
    if text == "T":  # trace: too small to measure
        return 0.0
    try:
        return float(text)
    except ValueError:  # "M" (missing), "S" (part of a later multi-day total) or anything else
        return None


def acis_days(session, station_id: str, first: date, last: date) -> dict[date, tuple[float | None, ...]]:
    """Daily (high C, low C, rain mm, snow mm) for the same station from the Regional Climate Centers' ACIS service.

    ACIS takes the GHCN station id, is updated hourly and needs no key. Its values are text: "M" is missing and "T" is a
    trace (counted as 0). Snow comes in cm and is kept in mm, like the Open-Meteo values.
    """
    from forecasting.download import request_with_retries

    elems = [
        {"name": "maxt", "interval": "dly", "units": "degreeC"},
        {"name": "mint", "interval": "dly", "units": "degreeC"},
        {"name": "pcpn", "interval": "dly", "units": "mm"},
        {"name": "snow", "interval": "dly", "units": "cm"},
    ]
    body = {"sid": station_id, "sdate": first.isoformat(), "edate": last.isoformat(), "elems": elems, "output": "json"}
    payload = request_with_retries(session, "POST", ACIS_URL, json=body).json()
    if not isinstance(payload, dict):
        raise RuntimeError(f"ACIS gave an unexpected answer: {str(payload)[:200]}")
    if payload.get("error"):
        raise RuntimeError(f"ACIS answered: {payload['error']}")
    out: dict[date, tuple[float | None, ...]] = {}
    for row in payload.get("data") or []:
        if len(row) < 5:
            continue
        hi, lo, rain, snow = (_acis_number(v) for v in row[1:5])
        out[date.fromisoformat(row[0])] = (hi, lo, rain, None if snow is None else snow * 10.0)
    return out


def _gap_values(conn: psycopg.Connection, session, station_id: str, newest: date, yesterday: date) -> tuple[dict[date, tuple], list[str]]:
    """Values for the days after `newest` up to yesterday: each day comes from the first source in GAP_SOURCES that has it."""
    first = newest + timedelta(days=1)
    wanted = {first + timedelta(days=i) for i in range((yesterday - first).days + 1)}
    merged: dict[date, tuple] = {}
    used: list[str] = []
    for source in GAP_SOURCES:
        if not wanted - set(merged):
            break
        try:
            if source == "open_meteo":
                place = conn.execute("SELECT ST_Y(geom), ST_X(geom) FROM weather_stations WHERE station_id = %s", (station_id,)).fetchone()
                if place is None:
                    continue
                values = open_meteo_days(session, place[0], place[1], (yesterday - newest).days + 1)
            else:
                values = acis_days(session, station_id, first, yesterday)
        except Exception:  # noqa: BLE001 (a source that cannot be reached must never stop the update; the next one is tried)
            continue
        added = False
        for day, value in sorted(values.items()):
            if day in wanted and day not in merged and value[0] is not None and value[1] is not None:
                merged[day] = value
                added = True
        if added:
            used.append(source)
    return merged, used


def fill_weather_gap(conn: psycopg.Connection, session, last: dict[str, str | None], today: date | None = None) -> dict[str, str]:
    """Fill the days after each station's newest day (up to yesterday) with estimated values (Level 1 areas only).

    The station files lag several days, so without this the 14- and 30-day weather factors describe an old week. Sources,
    in order (GAP_SOURCES): NOAA's ACIS service for the same station, then Open-Meteo at the station's position for any
    day still missing. Returns when the estimated days start and end and which sources were used; nothing is filled (and
    nothing fails) when no source can be reached.
    """
    today = today or datetime.now(ZoneInfo(LOCAL_TZ)).date()
    yesterday = today - timedelta(days=1)
    first_day: date | None = None
    last_day: date | None = None
    sources_used: set[str] = set()
    for station_id, newest_text in last.items():
        if newest_text is None:
            continue
        newest = date.fromisoformat(newest_text)
        gap = (yesterday - newest).days
        if gap <= 0 or gap > MAX_FILL_DAYS:
            continue
        values, used = _gap_values(conn, session, station_id, newest, yesterday)
        rows = [(station_id, day, hi, lo, rain, snow, None) for day, (hi, lo, rain, snow) in sorted(values.items())]
        if not rows:
            continue
        conn.execute("DELETE FROM weather_daily WHERE station_id = %s AND date > %s", (station_id, newest))
        load.copy_rows(conn, "weather_daily", ["station_id", "date", "tmax_c", "tmin_c", "prcp_mm", "snow_mm", "snwd_mm"], rows)
        first_day = rows[0][1] if first_day is None else min(first_day, rows[0][1])
        last_day = rows[-1][1] if last_day is None else max(last_day, rows[-1][1])
        sources_used.update(used)
    if first_day is None or last_day is None:
        return {}
    credits = {"open_meteo": OPEN_METEO_CREDIT, "acis": ACIS_CREDIT}
    return {
        "estimated_from": str(first_day),
        "estimated_through": str(last_day),
        "estimated_source": "; ".join(credits[name] for name in GAP_SOURCES if name in sources_used),
    }


def refresh_weather(conn: psycopg.Connection, area: areas.Area, session, fill_gap: bool = False) -> dict[str, str | None]:
    src = areas.ready_sources(area)
    for station in src["weather"]["stations"]:
        download_file(session, src["weather"]["url_template"].format(station=station["id"]), area.raw_dir / f"weather_{station['id']}.csv")
    last = reload_weather(conn, area.raw_dir, src)
    if fill_gap:
        last = {**last, **fill_weather_gap(conn, session, last)}
    return last


# ---------- new Chicago 311 reports ----------


def download_new_reports(conn: psycopg.Connection, area: areas.Area, session, sleep=None) -> int:
    """Add the reports created since the newest one we have (the new 311 system only). Returns how many were added."""
    src = areas.ready_sources(area)
    cfg, portal = src["potholes_current"], src["portal"]
    newest = conn.execute("SELECT max(created_at) FROM pothole_reports WHERE source = 'potholes_current'").fetchone()[0]
    where = cfg["where"] + (f" AND created_date >= '{newest.isoformat(timespec='seconds')}'" if newest else "")
    path = area.raw_dir / "potholes_current_new.csv"
    kwargs = {"sleep": sleep} if sleep else {}
    download_socrata_csv(
        session,
        base_url=portal["base_url"],
        dataset_id=cfg["dataset_id"],
        select=cfg["select"],
        where=where,
        page_size=portal["page_size"],
        out_path=path,
        **kwargs,
    )
    rows = list(load.parse_pothole_csv(path, "potholes_current", cfg, src["bbox"], Counter(), f"outside_{area.key}"))
    conn.execute("CREATE TEMP TABLE new_reports (LIKE pothole_reports INCLUDING DEFAULTS) ON COMMIT DROP")
    columns = ["source", "request_id", "created_at", "is_duplicate", "status", "latitude", "longitude", "location_issue"]
    load.copy_rows(conn, "new_reports", columns, rows)
    column_list = ", ".join(columns)
    added = conn.execute(
        f"INSERT INTO pothole_reports ({column_list}) SELECT {column_list} FROM new_reports ON CONFLICT DO NOTHING"  # noqa: S608 (constant names)
    ).rowcount
    conn.execute(
        "UPDATE pothole_reports SET geom = ST_SetSRID(ST_MakePoint(longitude, latitude), 4326) "
        "WHERE location_issue IS NULL AND geom IS NULL"
    )
    conn.execute(
        "UPDATE pothole_reports p SET community_area = a.area_number FROM community_areas a "
        "WHERE p.community_area IS NULL AND p.geom IS NOT NULL AND ST_Intersects(a.geom, p.geom)"
    )
    return added


# ---------- weekly Chicago levels ----------


def load_model(models_dir: Path):
    """The app's model, only if its file has the fingerprint recorded when it was made (like the trial photo model)."""
    info = json.loads((models_dir / MODELS_JSON).read_text(encoding="utf-8"))
    path = models_dir / MODEL_FILE
    if sha256_file(path) != info["fingerprints"][MODEL_FILE]:
        raise SystemExit(f"{path.name} changed since it was made (fingerprint mismatch); the app refuses it.")
    return joblib.load(path), info["version"]


def contributions(model, x: np.ndarray) -> np.ndarray:
    """How much each input pushes each section's B1 score up or down (logistic regression: weight x scaled input)."""
    prepare, logistic = model.named_steps["prepare"], model.named_steps["model"]
    transformed = prepare.transform(x)
    if hasattr(transformed, "toarray"):
        transformed = transformed.toarray()
    parts = np.asarray(transformed, dtype=float) * logistic.coef_[0]
    out = np.zeros((x.shape[0], x.shape[1]))
    for column, name in enumerate(prepare.get_feature_names_out()):
        match = re.search(r"x(\d+)", name.split("__", 1)[-1])
        if match:
            out[:, int(match.group(1))] += parts[:, column]
    return out


def level_counts(n: int) -> tuple[int, int]:
    """How many sections are high and medium (F4-D2): the top 1%, then the rest of the top 10%."""
    high = math.ceil(HIGH_SHARE * n) if n else 0
    return high, max(math.ceil(TOP_SHARE * n) - high, 0)


def weekly_levels(
    conn: psycopg.Connection, monday: date, cfg: dict[str, Any], crs: str, model, top_reasons: int = 3
) -> list[dict[str, Any]]:
    """Rank, level, reasons and missing inputs for every section on one Monday (inputs use only days before it)."""
    from forecasting import weekly

    store = weekly.monday_store(conn, monday, cfg, crs)
    x = store.matrix(0)
    score = model.predict_proba(x)[:, 1]
    order = np.argsort(-score, kind="stable")
    rank = np.empty(len(order), dtype=int)
    rank[order] = np.arange(1, len(order) + 1)
    n_high, n_medium = level_counts(len(order))
    push = contributions(model, x)
    names = feature_names()
    out = []
    for i, section_id in enumerate(store.meta["section_ids"]):
        best = [j for j in np.argsort(-push[i]) if push[i, j] > 0][:top_reasons]
        out.append(
            {
                "section_id": section_id,
                "rank": int(rank[i]),
                "level": "high" if rank[i] <= n_high else "medium" if rank[i] <= n_high + n_medium else "low",
                "reasons": [
                    {
                        "input": names[j],
                        "value": None if np.isnan(x[i, j]) else round(float(x[i, j]), 2),
                        "push": round(float(push[i, j]), 3),
                    }
                    for j in best
                ],
                "missing_inputs": [names[j] for j in np.flatnonzero(np.isnan(x[i]))],
                "monitor_value": round(float(score[i]), 5),
            }
        )
    return out


# ---------- project areas ----------


def project_area_key(project_id: str) -> str:
    return "p_" + project_id.replace("-", "")[:12]


def _geometry_box(geometry: dict[str, Any]) -> tuple[float, float, float, float] | None:
    """(west, south, east, north) of a GeoJSON geometry, or None when it has no coordinates."""
    xs: list[float] = []
    ys: list[float] = []

    def walk(node: Any) -> None:
        if isinstance(node, (list, tuple)) and len(node) >= 2 and all(isinstance(v, (int, float)) for v in node[:2]):
            xs.append(float(node[0]))
            ys.append(float(node[1]))
        elif isinstance(node, (list, tuple)):
            for item in node:
                walk(item)

    walk(geometry.get("coordinates"))
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def regional_bus_feed(box: tuple[float, float, float, float] | None, feeds: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """The transit feed whose area covers most of the project's box (at least a quarter of it), or None."""
    if box is None:
        return None
    if feeds is None:
        feeds = (settings.load_config("regional-bus-feeds.yaml") or {}).get("feeds") or {}
    west, south, east, north = box
    area = max((east - west) * (north - south), 1e-9)
    best: tuple[float, dict[str, Any]] | None = None
    for feed in feeds.values():
        fw, fs, fe, fn = feed["bbox"]
        share = max(0.0, min(east, fe) - max(west, fw)) * max(0.0, min(north, fn) - max(south, fs)) / area
        if share >= 0.25 and (best is None or share > best[0]):
            best = (share, feed)
    return best[1] if best else None


def write_project_area(project_id: str, project_name: str, boundary_geojson: dict[str, Any], base: Path | None = None) -> Path:
    """The area file for a project outside Chicago (Level 1): its survey area is the boundary. Returns the area folder."""
    base = base or settings.FORECAST_DIR / "data" / "_project_areas"
    key = project_area_key(project_id)
    base.mkdir(parents=True, exist_ok=True)
    boundary = base / f"{key}.geojson"
    boundary.write_text(
        json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {}, "geometry": boundary_geojson}]}),
        encoding="utf-8",
    )
    area = {
        "name": project_name,
        "schema": key,
        "level": 1,
        "boundary": {"geojson_file": str(boundary.resolve())},
        "weather_stations": "auto",
        "traffic_counts": "idot",  # Illinois counts; outside Illinois the box finds none, so traffic shows as missing
    }
    feed = regional_bus_feed(_geometry_box(boundary_geojson))
    if feed:  # a transit feed covers this project: its routes become the bus-route risk factor
        area["bus_routes"] = {k: feed[k] for k in ("gtfs_url", "route_fields", "name_fields", "licence")}
    (base / f"{key}.yaml").write_text(
        "# Written by the app for one project (F4b). Do not edit by hand.\n" + yaml.safe_dump(area, sort_keys=False), encoding="utf-8"
    )
    return base


def setup_project_area(url: str, key: str, areas_dir: Path, rules: dict[str, Any], session=None) -> areas.Area:
    """Area check, downloads and load for one project area (the same steps as scripts/forecast-area.bat)."""
    from forecasting import area_check
    from forecasting.download import download_all

    area = areas.load_area(key, areas_dir=areas_dir)
    area_check.run(area, rules, terms_confirmed=False, session=session)
    download_all(area.raw_dir, areas.ready_sources(area, need_box=False), rules, terms_confirmed=False, session=session)
    load.run_load(url, area.raw_dir, areas.ready_sources(area), rules, schema=area.schema)
    return area


def passed_transfer_test(area: areas.Area) -> bool:
    """Naperville plan N3: a city other than Chicago gets tested levels only after its locked transfer test passed."""
    path = area.reports_dir / "transfer-test.json"
    return path.exists() and json.loads(path.read_text(encoding="utf-8")).get("outcome") == "PASS"


def in_area_boundary(conn: psycopg.Connection, area: areas.Area, boundary_ewkt: str) -> bool:
    """True when the project's centre lies inside the area's own boundary (its downloaded boundary.geojson)."""
    path = area.raw_dir / "boundary.geojson"
    if not path.exists():
        return False
    geometry = json.loads(path.read_text(encoding="utf-8"))["features"][0]["geometry"]
    row = conn.execute(
        "SELECT ST_Intersects(ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326), ST_PointOnSurface(ST_GeomFromEWKT(%s)))",
        (json.dumps(geometry), boundary_ewkt),
    ).fetchone()
    return bool(row[0])


def refresh_city_reports(conn: psycopg.Connection, area: areas.Area, session) -> int:
    """Weekly, for a tested city with its own open data (e.g. Naperville): download its pothole reports again and
    replace only its own rows (small: a few hundred a year). Returns how many reports are new."""
    from forecasting import transfer
    from forecasting.cities import load_city_potholes
    from forecasting.download import download_all

    src = areas.ready_sources(area)
    before = conn.execute("SELECT count(*) FROM pothole_reports").fetchone()[0]
    download_all(area.raw_dir, src, settings.rules(), terms_confirmed=False, only="potholes_city", force=True, session=session)
    load_city_potholes(conn, area.raw_dir, src, Counter())
    same = src["city_potholes"].get("same_pothole")
    if same:
        transfer.mark_same_potholes(conn, same)
    return conn.execute("SELECT count(*) FROM pothole_reports").fetchone()[0] - before


def in_chicago(conn: psycopg.Connection, boundary_ewkt: str) -> bool:
    """True when the project's centre lies inside the City of Chicago (the Chicago area's districts)."""
    row = conn.execute(
        "SELECT EXISTS (SELECT 1 FROM chicago.community_areas a WHERE ST_Intersects(a.geom, ST_PointOnSurface(ST_GeomFromEWKT(%s))))",
        (boundary_ewkt,),
    ).fetchone()
    return bool(row[0])


def sections_in(conn: psycopg.Connection, schema: str, boundary_ewkt: str) -> list[tuple]:
    """(section_id, name, highway, length_m, EWKT line) of the area's sections that touch the project boundary."""
    query = sql.SQL(
        "SELECT section_id, name, highway, length_m, ST_AsEWKT(geom) FROM {}.road_sections "
        "WHERE ST_Intersects(geom, ST_GeomFromEWKT(%s)) ORDER BY section_id"
    ).format(sql.Identifier(schema))
    return conn.execute(query, (boundary_ewkt,)).fetchall()
