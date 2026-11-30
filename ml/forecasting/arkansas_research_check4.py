"""Arkansas research check, round 4 (read-only): follow the round 3 leads.

Run: scripts\\arkansas-research-check4.bat. Log: backend\\arkansas_research_check4.log
A token or 403 answer is a block and is not worked around.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arkansas_research_check as c  # noqa: E402
from arkansas_research_check import get, gj, head, out  # noqa: E402

CDX = "https://web.archive.org/cdx/search/cdx"


def cdx(url, **kw):
    p = {"url": url, "output": "json", "fl": "timestamp,original,length,statuscode",
         "collapse": "urlkey", "limit": "60"}
    p.update(kw)
    st, body = get(CDX, p)
    if st != 200:
        out("  CDX %s -> %s %s" % (url, st, str(body)[:80]))
        return []
    try:
        return json.loads(body)[1:]
    except Exception:
        return []


def a_lr_311():
    head("A", "Archived Little Rock 311 request data (Wayback)")
    seen = {}
    for pat in ("data.littlerock.gov/Basic-City-Services/*311*", "data.littlerock.gov/*311*",
                "data.littlerock.gov/*Service-Requests*", "data.littlerock.gov/*Citizen*"):
        for r in cdx(pat, matchType="prefix" if "*" not in pat else "exact"):
            seen[r[1]] = r
    out("  311-looking captures: %d" % len(seen))
    ids = set()
    for u, r in sorted(seen.items()):
        out("    %s %s len=%s" % (r[0], u, r[2]))
        m = re.search(r"/([a-z0-9]{4}-[a-z0-9]{4})(?:/|$|\?)", u)
        if m:
            ids.add(m.group(1))
    out("  dataset ids seen: %s" % sorted(ids))
    for i in sorted(ids):
        rows = cdx("data.littlerock.gov/api/views/%s/*" % i)
        rows += cdx("data.littlerock.gov/resource/%s*" % i)
        out("  %s: %d data captures" % (i, len(rows)))
        for r in rows[:8]:
            out("    %s %s len=%s status=%s" % tuple(r))
    st, body = get("https://web.archive.org/cdx/search/cdx", {
        "url": "data.littlerock.gov/api/views/*", "output": "json", "limit": "400",
        "filter": "original:.*rows\\.(csv|json).*", "fl": "timestamp,original,length"})
    try:
        rows = json.loads(body)[1:]
    except Exception:
        rows = []
    out("  all rows.csv/rows.json captures on the domain: %d" % len(rows))
    for r in sorted(rows, key=lambda r: -int(r[2] or 0))[:25]:
        out("    %s %s len=%s" % tuple(r))


def b_springdale():
    head("B", "Springdale city ArcGIS server (gis1.springdalear.gov)")
    root = "https://gis1.springdalear.gov/sprd/rest/services"
    d, note = gj(root)
    if d is None:
        out("  root -> %s" % note)
        return
    out("  folders: %s" % d.get("folders"))
    for s in d.get("services", []):
        out("    %s (%s)" % (s["name"], s["type"]))
    for f in d.get("folders", []):
        d2, n2 = gj(root + "/" + f)
        if d2 is None:
            out("  folder %s -> %s" % (f, n2))
            continue
        for s in d2.get("services", []):
            out("    %s (%s)" % (s["name"], s["type"]))


def c_memphis():
    head("C", "Memphis 311 (neighbour cross-check): potholes and dates")
    base = "https://311.memphistn.gov/server/rest/services/311/311_Request_Map_PROD/FeatureServer/0"
    stats = json.dumps([{"statisticType": "min", "onStatisticField": "REPORTED_DATE", "outStatisticFieldName": "lo"},
                        {"statisticType": "max", "onStatisticField": "REPORTED_DATE", "outStatisticFieldName": "hi"},
                        {"statisticType": "count", "onStatisticField": "OBJECTID", "outStatisticFieldName": "n"}])
    q, n = gj(base + "/query", {"where": "1=1", "outStatistics": stats})
    out("  all: %s" % (q.get("features") if q else n))
    q, n = gj(base + "/query", {"where": "REQUEST_TYPE LIKE '%othole%'", "outStatistics": stats})
    out("  pothole types: %s" % (q.get("features") if q else n))
    q, n = gj(base + "/query", {"where": "REQUEST_TYPE LIKE '%othole%'", "outFields": "REQUEST_TYPE",
                                "returnDistinctValues": "true", "returnGeometry": "false"})
    out("  pothole request types: %s" % ([f["attributes"]["REQUEST_TYPE"] for f in q.get("features", [])] if q else n))


def main():
    out("Arkansas research check round 4 (read-only). User-Agent: " + c.UA)
    for t in (a_lr_311, b_springdale, c_memphis):
        try:
            t()
        except Exception as e:
            out("  test crashed: %r (continuing)" % e)
    out("")
    out("Done. Paste this output back, or send backend\\arkansas_research_check4.log")
    try:
        log = os.path.join(c.ROOT, "backend", "arkansas_research_check4.log")
        os.makedirs(os.path.dirname(log), exist_ok=True)
        with open(log, "w", encoding="utf-8") as fh:
            fh.write("\n".join(c._log))
    except Exception as e:
        print("could not write log: %r" % e)


if __name__ == "__main__":
    main()
