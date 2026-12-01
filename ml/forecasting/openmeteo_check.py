"""Read-only: can Open-Meteo fill the days after our station data ends? Compares it with the station values.

Run: scripts\\openmeteo-check.bat. Log: backend\\openmeteo-check.log
"""
import json
import os
import urllib.parse
import urllib.request

import psycopg

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LOG = os.path.join(ROOT, "backend", "openmeteo-check.log")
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
    return {t: (a, b, c, s) for t, a, b, c, s in zip(d["time"], d["temperature_2m_max"], d["temperature_2m_min"], d["precipitation_sum"], d["snowfall_sum"])}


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
                data = om(lat, lon)
            except Exception as e:
                out("  Open-Meteo failed: %r" % e)
                continue
            rows = conn.execute("SELECT date, tmax_c, tmin_c, prcp_mm FROM %s.weather_daily WHERE station_id=%%s AND date >= current_date - 40 ORDER BY date" % sc, (st,)).fetchall()
            st_by = {str(r[0]): r for r in rows}
            last = max(st_by) if st_by else None
            out("  station data ends %s; Open-Meteo has %s to %s" % (last, min(data), max(data)))
            dt, dn, dp, n, fz_ok, fz_n = [], [], [], 0, 0, 0
            for day, (a, b, c, s) in sorted(data.items()):
                r = st_by.get(day)
                if r and r[1] is not None and r[2] is not None and a is not None and b is not None:
                    dt.append(a - float(r[1]))
                    dn.append(b - float(r[2]))
                    if r[3] is not None and c is not None:
                        dp.append(c - float(r[3]))
                    fz_n += 1
                    fz_ok += int((float(r[2]) <= 0) == (b <= 0))
            if dt:
                mean = lambda x: sum(x) / len(x)
                mae = lambda x: sum(abs(v) for v in x) / len(x)
                out("  overlap days: %d | highs: bias %+.1f C, typical error %.1f C | lows: bias %+.1f C, typical error %.1f C" % (len(dt), mean(dt), mae(dt), mean(dn), mae(dn)))
                if dp:
                    out("  rain: typical error %.1f mm/day over %d days" % (mae(dp), len(dp)))
                out("  freezing-night agreement (low <= 0 C): %d of %d days" % (fz_ok, fz_n))
            out("  days after the station data ends (Open-Meteo high / low C, rain mm, snow cm):")
            for day, (a, b, c, s) in sorted(data.items()):
                if last is None or day > last:
                    out("    %s  %s / %s  rain %s  snow %s" % (day, a, b, c, s))
    out("")
    out("Done. Paste this back, or send backend\\openmeteo-check.log")
    with open(LOG, "w", encoding="utf-8") as fh:
        fh.write("\n".join(_log))


if __name__ == "__main__":
    main()
