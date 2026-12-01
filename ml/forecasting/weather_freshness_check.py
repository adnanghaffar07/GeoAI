"""Read-only: how new is the weather in the database and at NOAA, per station, for the Arkansas areas.

Run: scripts\\weather-freshness-check.bat. Log: backend\\weather-freshness-check.log
"""
import os
import re
import sys
import urllib.request

import psycopg

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
URL = "https://www.ncei.noaa.gov/data/global-historical-climatology-network-daily/access/%s.csv"
LOG = os.path.join(ROOT, "backend", "weather-freshness-check.log")
_log = []


def out(m=""):
    print(m)
    _log.append(str(m))


def noaa_tail(station):
    req = urllib.request.Request(URL % station, headers={"User-Agent": "GeoInfraLens-forecast-research/0.1", "Range": "bytes=-6000"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read().decode("utf-8", "replace")
            status = r.status
    except Exception as e:
        return None, "error %r" % e
    dates = re.findall(r'"(\d{4}-\d{2}-\d{2})"', body)
    rows = [l for l in body.splitlines() if re.match(r'"?[A-Z0-9]+"?,"?\d{4}-\d{2}-\d{2}', l)]
    both = [l for l in rows if re.search(r'"?TMAX"?', l)]
    return (max(dates) if dates else None), "http %s, %d bytes tail, last line: %s" % (status, len(body), (rows[-1][:120] if rows else "-"))


def main():
    url = os.environ.get("FORECAST_DATABASE_URL")
    if not url:
        out("Set FORECAST_DATABASE_URL first (the .bat does this).")
        return
    with psycopg.connect(url) as conn:
        schemas = [r[0] for r in conn.execute("SELECT schema_name FROM information_schema.schemata WHERE schema_name IN ('fayetteville_ar','little_rock','chicago','naperville')")]
        out("schemas found: %s" % schemas)
        for sc in schemas:
            out("")
            out("=== %s ===" % sc)
            try:
                rows = conn.execute(
                    "SELECT station_id, max(date), max(date) FILTER (WHERE tmax_c IS NOT NULL AND tmin_c IS NOT NULL), count(*) "
                    "FROM %s.weather_daily GROUP BY station_id ORDER BY station_id" % sc).fetchall()
            except Exception as e:
                out("  no weather table: %r" % e)
                conn.rollback()
                continue
            for sid, mx, mx_temp, n in rows:
                last, note = noaa_tail(sid)
                out("  %s: database newest day %s (newest with both temperatures %s), %d rows | NOAA newest day %s | %s" % (sid, mx, mx_temp, n, last, note))
    out("")
    out("Done. Paste this back, or send backend\\weather-freshness-check.log")
    with open(LOG, "w", encoding="utf-8") as fh:
        fh.write("\n".join(_log))


if __name__ == "__main__":
    main()
