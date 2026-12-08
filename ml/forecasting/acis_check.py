"""Read-only: does NOAA's ACIS service have the days after our station files end, for the same stations? Compares it with the station values and Open-Meteo.

Run: scripts\\acis-check.bat. Log: backend\\acis-check.log
"""
import json
import os
import urllib.parse
import urllib.request

import psycopg

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LOG = os.path.join(ROOT, "backend", "acis-check.log")
# (schema, station, latitude, longitude): the airport stations' own coordinates from the NOAA files
CASES = [("fayetteville_ar", "USW00093993", 36.01027, -94.16824), ("fayetteville_ar", "USW00053922", 36.28975, -94.31152),
         ("little_rock", "USW00013963", 34.72727, -92.2358), ("little_rock", "USW00003952", 34.8353, -92.2596),
         ("chicago", "USW00014819", 41.78412, -87.75514)]
_log = []


def out(m=""):
    print(m)
    _log.append(str(m))


def om(lat, lon):
    q = {"latitude": lat, "longitude": lon, "past_days": 30, "forecast_days": 1, "timezone": "America/Chicago",
         "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,snowfall_sum"}
    url = "https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(q)
    req = urllib.request.Request(url, headers={"User-Agent": "GeoInfraLens-forecast-research/0.1"})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.loads(r.read().decode())["daily"]
    return {t: (a, b, c) for t, a, b, c in zip(d["time"], d["temperature_2m_max"], d["temperature_2m_min"], d["precipitation_sum"])}


def num(v):
    v = str(v).strip()
    if v == "T":
        return 0.0
    try:
        return float(v)
    except ValueError:
        return None


def acis(station):
    from datetime import date, timedelta
    body = {"sid": station, "sdate": str(date.today() - timedelta(days=40)), "edate": str(date.today()), "output": "json",
            "elems": [{"name": "maxt", "interval": "dly", "units": "degreeC"}, {"name": "mint", "interval": "dly", "units": "degreeC"},
                      {"name": "pcpn", "interval": "dly", "units": "mm"}]}
    req = urllib.request.Request("https://data.rcc-acis.org/StnData", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "User-Agent": "GeoInfraLens-forecast-research/0.1"})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.loads(r.read().decode())
    if d.get("error"):
        raise RuntimeError(d["error"])
    return {row[0]: (num(row[1]), num(row[2]), num(row[3])) for row in d.get("data", [])}


def main():
    url = os.environ.get("FORECAST_DATABASE_URL")
    if not url:
        out("Set FORECAST_DATABASE_URL first (the .bat does this).")
        return
    with psycopg.connect(url) as conn:
        for sc, st, lat, lon in CASES:
            out("")
            out("=== %s %s (%.3f, %.3f) ===" % (sc, st, lat, lon))
            try:
                data = acis(st)
            except Exception as e:
                out("  ACIS failed: %r" % e)
                continue
            try:
                meteo = om(lat, lon)
            except Exception as e:
                meteo = {}
                out("  (Open-Meteo failed: %r, so no comparison with it)" % e)
            rows = conn.execute("SELECT date, tmax_c, tmin_c, prcp_mm FROM %s.weather_daily WHERE station_id=%%s AND date >= current_date - 40 ORDER BY date" % sc, (st,)).fetchall()
            st_by = {str(r[0]): r for r in rows}
            last = max(st_by) if st_by else None
            have = [d for d, v in data.items() if v[0] is not None and v[1] is not None]
            out("  our station file ends %s; ACIS has complete days up to %s" % (last, max(have) if have else "(none)"))
            dt, dn, dp = [], [], []
            for day, (a, b, c) in sorted(data.items()):
                r = st_by.get(day)
                if r and r[1] is not None and r[2] is not None and a is not None and b is not None:
                    dt.append(a - float(r[1]))
                    dn.append(b - float(r[2]))
                    if r[3] is not None and c is not None:
                        dp.append(c - float(r[3]))
            mean = lambda x: sum(x) / len(x)
            mae = lambda x: sum(abs(v) for v in x) / len(x)
            if dt:
                out("  vs our station file, %d overlap days: highs bias %+.1f C (error %.1f), lows bias %+.1f C (error %.1f)" % (len(dt), mean(dt), mae(dt), mean(dn), mae(dn)))
                if dp:
                    out("  rain: typical difference %.1f mm/day over %d days" % (mae(dp), len(dp)))
            out("  days after our file ends (ACIS high / low C, rain mm | Open-Meteo high / low C, rain mm):")
            for day, (a, b, c) in sorted(data.items()):
                if last is None or day > last:
                    out("    %s  ACIS %s / %s rain %s | Open-Meteo %s" % (day, a, b, c, meteo.get(day)))
    out("")
    out("Done. Paste this back, or send backend\\acis-check.log")
    with open(LOG, "w", encoding="utf-8") as fh:
        fh.write("\n".join(_log))


if __name__ == "__main__":
    main()
