"""Dataset check, round 3 (read-only): follow-up to round 2.

Run: scripts\\dataset-check-round3.bat. Log: backend\\dataset_check_round3.log
Only reads public pages and services. A token or login answer is a block and is not worked around.

Parts:
  A  Memphis: which request types count as pothole, and do the rows carry a location
  B  Kansas City: all datasets (old 311 system and the newer one), columns, pothole counts per year
  C  Louisville: service names used for potholes (so the filter is not just a word search)
  D  Washington DC: pothole counts per year, 2017 to 2026
  E  ARDOT: the public traffic count service and what else is public there (pavement condition?)
  F  Naperville-area pavement and resurfacing services found in round 2: whose are they, what is in them
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arkansas_research_check as c  # noqa: E402
import dataset_check_round2 as r2  # noqa: E402
from arkansas_research_check import get, gj, head, out, explore, layer_report, walk  # noqa: E402

MEMPHIS = "https://311.memphistn.gov/server/rest/services/311/311_Request_Map_PROD/FeatureServer/0"
LOUISVILLE_2024 = "https://services1.arcgis.com/79kfd2K6fskCAkyg/arcgis/rest/services/Louisville_Metro_KY_Metro_311_Service_Requets_2024/FeatureServer/0"
DC_BASE = "https://maps2.dcgis.dc.gov/dcgis/rest/services/DCGIS_DATA/ServiceRequests/FeatureServer/"
ARDOT_ADT = "https://gis.ardot.gov/referenced/rest/services/SIR_TIS/Average_Daily_Traffic_Points/FeatureServer"
NAP_ORG = "https://services1.arcgis.com/rXJ6QApc2sOtl1Pd/arcgis/rest/services/"
NAP_SERVICES = ("2027_Resurfacing_Roads", "2026WindshieldSurvey", "WindshieldSurveys2017", "Pavement23", "PavementPlanner2025")


def stat_group(layer_url, field, where="1=1", n=40):
    stats = json.dumps([{"statisticType": "count", "onStatisticField": field, "outStatisticFieldName": "n"}])
    d, note = gj(layer_url + "/query", {"where": where, "outStatistics": stats, "groupByFieldsForStatistics": field,
                                         "orderByFields": "n DESC", "resultRecordCount": n})
    if d is None:
        out("    group by %s -> %s" % (field, note))
        return
    for ft in d.get("features", []):
        a = ft["attributes"]
        out("    %6s  %s" % (a.get("n"), str(a.get(field))[:90]))


def part_a():
    head("A", "Memphis: pothole request types and location")
    w = r2.where_pothole("REQUEST_TYPE")
    out("  request types that mention pothole:")
    stat_group(MEMPHIS, "REQUEST_TYPE", w)
    d, note = gj(MEMPHIS + "/query", {"where": w, "outFields": "REQUEST_TYPE,REPORTED_DATE,Location_Address,REQUEST_STATUS",
                                       "resultRecordCount": 3, "returnGeometry": "true", "outSR": "4326"})
    if d:
        for ft in d.get("features", []):
            out("  sample: %s geometry=%s" % (json.dumps(ft.get("attributes"), default=str)[:200], ft.get("geometry")))
    else:
        out("  sample -> %s" % note)
    out("  request status for pothole rows:")
    stat_group(MEMPHIS, "REQUEST_STATUS", w, 10)
    d, _ = gj(MEMPHIS + "/query", {"where": "(%s) AND UPPER(REQUEST_TYPE) NOT LIKE '%%ALLEY%%'" % w, "returnCountOnly": "true"})
    out("  pothole rows without 'alley' in the type: %s" % (d.get("count") if d else "unknown"))


def part_b():
    head("B", "Kansas City open data: every 311 and pothole dataset")
    dom = "data.kcmo.org"
    seen = set()
    for q in ("311", "pothole", "service requests", "myKCMO"):
        st, body = get("https://api.us.socrata.com/api/catalog/v1", {"domains": dom, "search_context": dom, "q": q, "only": "datasets", "limit": 20})
        try:
            res = json.loads(body).get("results", []) if st == 200 else []
        except Exception:
            res = []
        for r in res:
            rs = r.get("resource", {})
            if rs.get("id") in seen:
                continue
            seen.add(rs.get("id"))
            out("  %s | %s | updated %s | licence %s" % (rs.get("name"), rs.get("id"), str(rs.get("updatedAt"))[:10], r.get("metadata", {}).get("license") or "-"))
            if re.search(r"311|pothole|request", rs.get("name") or "", re.I):
                soda_cols_and_count(dom, rs.get("id"))


def soda_cols_and_count(dom, ds_id):
    st, body = get("https://%s/api/views/%s.json" % (dom, ds_id))
    if st == 200:
        try:
            cols = json.loads(body).get("columns") or []
            out("    columns: " + ", ".join(x.get("fieldName", "") for x in cols)[:500])
        except Exception:
            pass
    r2.soda_pothole(dom, ds_id)


def part_c():
    head("C", "Louisville: service names (2024 layer)")
    out("  top service names overall:")
    stat_group(LOUISVILLE_2024, "service_name", "1=1", 25)
    out("  service names on rows whose text mentions pothole:")
    stat_group(LOUISVILLE_2024, "service_name", r2.where_pothole("description"), 10)
    d, _ = gj(LOUISVILLE_2024 + "/query", {"where": "1=1", "returnCountOnly": "true"})
    out("  total rows 2024: %s" % (d.get("count") if d else "unknown"))


def quick_count(layer_url):
    meta, note = gj(layer_url)
    if meta is None:
        out("  %s -> %s" % (layer_url, note))
        return
    fields = meta.get("fields") or []
    for f in fields:
        if f["type"] != "esriFieldTypeString" or not r2.TYPE_COLS.search(f["name"]):
            continue
        d, _ = gj(layer_url + "/query", {"where": r2.where_pothole(f["name"]), "returnCountOnly": "true"})
        if d and d.get("count"):
            t, _ = gj(layer_url + "/query", {"where": "1=1", "returnCountOnly": "true"})
            out("  %-38s field %-30s pothole rows %6s of %s" % (meta.get("name"), f["name"], d["count"], t.get("count") if t else "?"))
            return
    out("  %-38s no pothole rows found" % meta.get("name"))


def part_d():
    head("D", "Washington DC 311: pothole rows per yearly layer")
    for i in (8, 10, 11, 12, 15, 16, 18, 21):
        quick_count(DC_BASE + str(i))
    out("  Fields and sample for one year:")
    r2.arcgis_profile(DC_BASE + "16")


def part_e():
    head("E", "ARDOT: public traffic service and neighbours")
    d, note = gj(ARDOT_ADT)
    if d is None:
        out("  %s -> %s" % (ARDOT_ADT, note))
    else:
        out("  copyright: %s | description: %s" % (r2.clean(d.get("copyrightText"), 150), r2.clean(d.get("serviceDescription") or d.get("description"), 300)))
        for l in d.get("layers", [])[:3]:
            out("  layer %s = %s" % (l["id"], l["name"]))
            layer_report("%s/%s" % (ARDOT_ADT, l["id"]), c.LR_BOX, scan=False)
            layer_report("%s/%s" % (ARDOT_ADT, l["id"]), c.FAY_BOX, scan=False)
    out("")
    out("  everything public under /referenced and /rest services:")
    for root in ("https://gis.ardot.gov/referenced/rest/services", "https://gis.ardot.gov/server/rest/services", "https://gis.ardot.gov/hosted/rest/services"):
        svcs = walk(root)
        out("  %s: %d services" % (root, len(svcs)))
        out("  " + "; ".join("%s(%s)" % (n, t.replace("Server", "")) for n, t in svcs)[:3000])


def part_f():
    head("F", "Pavement and resurfacing services found by the Naperville searches")
    for name in NAP_SERVICES:
        svc = NAP_ORG + name + "/FeatureServer"
        d, note = gj(svc)
        out("")
        out("-- %s" % name)
        if d is None:
            out("  -> %s" % note)
            continue
        out("  description: %s | copyright: %s" % (r2.clean(d.get("serviceDescription") or d.get("description"), 200), r2.clean(d.get("copyrightText"), 100)))
        ex = d.get("fullExtent") or d.get("initialExtent") or {}
        out("  extent (xmin,ymin,xmax,ymax, wkid %s): %s" % ((ex.get("spatialReference") or {}).get("latestWkid"), [round(ex.get(k) or 0) for k in ("xmin", "ymin", "xmax", "ymax")]))
        for l in d.get("layers", [])[:2]:
            out("  layer %s = %s" % (l["id"], l["name"]))
            layer_report("%s/%s" % (svc, l["id"]), None, scan=False)


def main():
    out("Dataset check round 3. User-Agent: " + c.UA)
    for fn in (part_a, part_b, part_c, part_d, part_e, part_f):
        try:
            fn()
        except Exception as e:
            out("  part %s crashed: %r" % (fn.__name__, e))
    out("")
    out("Done. Paste this output back, or send backend\\dataset_check_round3.log")
    with open(os.path.join(c.ROOT, "backend", "dataset_check_round3.log"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(c._log))


if __name__ == "__main__":
    main()
