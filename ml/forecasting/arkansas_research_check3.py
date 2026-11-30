"""Arkansas research check, round 3 (read-only): hunt for dated request history.

Run: scripts\\arkansas-research-check3.bat. Log: backend\\arkansas_research_check3.log
A token or 403 answer is a block and is not worked around.
"""
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arkansas_research_check as c  # noqa: E402
from arkansas_research_check import get, gj, head, out  # noqa: E402

AGO = "https://www.arcgis.com/sharing/rest/search"
CITIES = ["Little Rock", "North Little Rock", "Fayetteville", "Springdale", "Rogers", "Bentonville",
          "Conway", "Fort Smith", "Jonesboro", "Sherwood", "Benton", "Bryant", "Lowell", "Siloam Springs"]
REQ = re.compile(r"request|311|issue|problem|report|citizen|pothole|work.?order|service", re.I)


def a_wayback():
    head("A", "Archives of the old Little Rock 311 dataset")
    urls = ["data.littlerock.gov", "data.littlerock.gov/Basic-City-Services/*",
            "data.littlerock.gov/api/views/*", "littlerock.gov/311*"]
    for u in urls:
        st, body = get("https://web.archive.org/cdx/search/cdx", {
            "url": u, "output": "json", "limit": "15", "filter": "statuscode:200", "collapse": "urlkey"})
        if st != 200:
            out("  CDX %s -> %s %s" % (u, st, str(body)[:80]))
            continue
        try:
            rows = json.loads(body)[1:]
        except Exception:
            rows = []
        out("  CDX %s -> %d captures" % (u, len(rows)))
        for r in rows[:15]:
            out("    %s %s" % (r[1], r[2]))
    for u in ("https://data.littlerock.gov/api/views/", "https://data.littlerock.gov/"):
        st, body = get("https://archive.org/wayback/available", {"url": u, "timestamp": "20200101"})
        out("  available %s -> %s %s" % (u, st, str(body)[:200]))


def b_agol():
    head("B", "ArcGIS Online public search: request/311/issue layers per city")
    for city in CITIES:
        q = '"%s" (311 OR request OR issue OR pothole OR "work order") AND (Arkansas OR AR)' % city
        d, note = gj(AGO, {"q": q, "num": "12", "sortField": "numviews", "sortOrder": "desc"})
        if d is None:
            out("  %s -> %s" % (city, note))
            continue
        out("  %s: %s results" % (city, d.get("total")))
        for r in d.get("results", []):
            if r.get("type") in ("Feature Service", "Map Service", "Web Map", "Web Mapping Application", "Dashboard", "Hub Site Application"):
                out("    [%s] %s | owner %s | %s" % (r["type"], r.get("title"), r.get("owner"), r.get("url") or r.get("id")))


def c_springdale():
    head("C", "Springdale Issue Reporter / MySpringdale")
    st, body = get("https://springdalear.gov/o/springdale/page/gis-and-interactive-mapping")
    out("  page -> %s" % st)
    if st == 200:
        for m in sorted(set(re.findall(r'https?://[^"\'\s<>]+', body))):
            if re.search(r"arcgis|issue|report|myspring|survey123|experience", m, re.I):
                out("    link: %s" % m)


def d_bentonville():
    head("D", "bentonville311.com")
    for u in ("https://bentonville311.com/", "https://bentonville311.com/robots.txt",
              "https://bentonville311.com/open-data", "https://bentonville311.com/api/open311/v2/services.json"):
        st, body = get(u)
        out("  %s -> %s, %d bytes" % (u, st, len(body) if isinstance(body, str) else 0))
        if st == 200 and isinstance(body, str):
            t = re.search(r"<title>(.*?)</title>", body, re.S | re.I)
            out("    title: %s" % (t.group(1).strip()[:100] if t else "-"))
            for m in sorted(set(re.findall(r'(?:href|src)="([^"]+)"', body)))[:40]:
                if re.search(r"data|map|api|open|report|public|issue", m, re.I):
                    out("    link: %s" % m)
            out("    first 200 chars: %r" % re.sub(r"\s+", " ", body[:200]))


def e_open311():
    head("E", "Open311 GeoReport v2 endpoints (public standard, read-only)")
    for name, u in [("Little Rock", "https://311.littlerock.gov/open311/v2/services.json"),
                    ("Fayetteville", "https://fayetteville-ar.gov/open311/v2/services.json"),
                    ("Bentonville", "https://bentonville311.com/open311/v2/services.json"),
                    ("Fort Smith", "https://fortsmithar.gov/open311/v2/services.json"),
                    ("SeeClickFix Arkansas", "https://seeclickfix.com/open311/v2/services.json")]:
        st, body = get(u)
        out("  %s %s -> %s %s" % (name, u, st, str(body)[:100].replace("\n", " ")))


def f_neighbours():
    head("F", "Neighbour cities with open request history (Memphis layer metadata)")
    base = "https://311.memphistn.gov/server/rest/services/311/311_Request_Map_PROD/FeatureServer/0"
    d, note = gj(base)
    if d is None:
        out("  Memphis meta -> %s" % note)
        return
    out("  layer: %s, max rows/request %s" % (d.get("name"), d.get("maxRecordCount")))
    out("  fields: %s" % ", ".join(f["name"] for f in d.get("fields", [])[:40]))
    q, n2 = gj(base + "/query", {"where": "1=1", "returnCountOnly": "true"})
    out("  rows: %s" % (q if q is not None else n2))
    stats = json.dumps([{"statisticType": "min", "onStatisticField": "REQUEST_DATE", "outStatisticFieldName": "lo"},
                        {"statisticType": "max", "onStatisticField": "REQUEST_DATE", "outStatisticFieldName": "hi"}])
    q, n2 = gj(base + "/query", {"where": "1=1", "outStatistics": stats})
    out("  date range (if the field is named REQUEST_DATE): %s" % (q.get("features") if q else n2))


def main():
    out("Arkansas research check round 3 (read-only). User-Agent: " + c.UA)
    for t in (a_wayback, b_agol, c_springdale, d_bentonville, e_open311, f_neighbours):
        try:
            t()
        except Exception as e:
            out("  test crashed: %r (continuing)" % e)
    out("")
    out("Done. Paste this output back, or send backend\\arkansas_research_check3.log")
    try:
        log = os.path.join(c.ROOT, "backend", "arkansas_research_check3.log")
        os.makedirs(os.path.dirname(log), exist_ok=True)
        with open(log, "w", encoding="utf-8") as fh:
            fh.write("\n".join(c._log))
    except Exception as e:
        print("could not write log: %r" % e)


if __name__ == "__main__":
    main()
