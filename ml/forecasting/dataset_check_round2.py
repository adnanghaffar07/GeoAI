"""Dataset check, round 2 (read-only): more free data for the prediction model.

Run: scripts\\dataset-check-round2.bat. Log: backend\\dataset_check_round2.log
Only reads public pages and services. A token, login or 401/403 answer is a block
and is not worked around. Nothing is downloaded except small counts and samples.

Parts:
  A  Memphis 311 (nearest big city to Arkansas): pothole requests per year, dates, terms
  B  Open-data portals (Socrata): Kansas City, Nashville, Memphis, Oklahoma City, Tulsa
  C  ArcGIS Online search: DC 311, Louisville 311 (and the pothole counts inside them)
  D  ARDOT portal (Arkansas traffic counts)
  E  Naperville and counties: city open data, permits, resurfacing, IDOT improvement program
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arkansas_research_check as c  # noqa: E402
from arkansas_research_check import get, gj, head, out, explore, layer_report  # noqa: E402

NAPERVILLE_BOX = (-88.25, 41.70, -88.05, 41.82)
TYPE_COLS = re.compile(r"request.?type|service|type|categor|problem|issue|descr|summary|subject|title|reason|topic", re.I)
DATE_PREF = re.compile(r"creat|report|open|request|submit|receiv|date", re.I)
TAGS = re.compile(r"<[^>]+>")


def clean(s, n=300):
    return re.sub(r"\s+", " ", TAGS.sub(" ", str(s or ""))).strip()[:n]


def where_pothole(field):
    return "UPPER(%s) LIKE '%%POTHOLE%%' OR UPPER(%s) LIKE '%%POT HOLE%%' OR UPPER(%s) LIKE '%%POT-HOLE%%'" % (field, field, field)


def arcgis_profile(layer_url):
    """Fields, terms text, and pothole counts per year for one ArcGIS layer."""
    meta, note = gj(layer_url)
    if meta is None:
        out("  %s -> %s" % (layer_url, note))
        return
    out("  LAYER %s (%s)" % (meta.get("name"), layer_url))
    for k in ("copyrightText", "description"):
        v = clean(meta.get(k))
        if v:
            out("    %s: %s" % (k, v))
    fields = meta.get("fields") or []
    out("    fields: " + ", ".join("%s[%s]" % (f["name"], f["type"].replace("esriFieldType", "")) for f in fields)[:900])
    q = layer_url + "/query"
    dates = [f["name"] for f in fields if f["type"] == "esriFieldTypeDate"]
    dates.sort(key=lambda n: (0 if DATE_PREF.search(n) else 1))
    strs = [f["name"] for f in fields if f["type"] == "esriFieldTypeString" and TYPE_COLS.search(f["name"] + " " + str(f.get("alias") or ""))]
    d, _ = gj(q, {"where": "1=1", "returnCountOnly": "true"})
    out("    total rows: %s" % (d.get("count") if d else "unknown"))
    done = False
    for fn in strs[:6]:
        w = where_pothole(fn)
        d, _ = gj(q, {"where": w, "returnCountOnly": "true"})
        if not d or not d.get("count"):
            continue
        out("    field %s: %s rows mention pothole" % (fn, d["count"]))
        d2, _ = gj(q, {"where": w, "outFields": fn, "returnDistinctValues": "true", "returnGeometry": "false", "resultRecordCount": 15})
        if d2:
            vals = [str(ft["attributes"].get(fn)) for ft in d2.get("features", [])]
            out("    values: " + "; ".join(v[:70] for v in vals))
        if dates:
            df = dates[0]
            stats = json.dumps([{"statisticType": "min", "onStatisticField": df, "outStatisticFieldName": "mn"},
                                {"statisticType": "max", "onStatisticField": df, "outStatisticFieldName": "mx"}])
            d3, _ = gj(q, {"where": w, "outStatistics": stats})
            if d3 and d3.get("features"):
                a = d3["features"][0]["attributes"]
                out("    date field %s: first %s, last %s (ms since 1970)" % (df, a.get("mn"), a.get("mx")))
            per = []
            for y in range(2014, 2027):
                wy = "(%s) AND %s >= timestamp '%d-01-01 00:00:00' AND %s < timestamp '%d-01-01 00:00:00'" % (w, df, y, df, y + 1)
                dy, _ = gj(q, {"where": wy, "returnCountOnly": "true"})
                if dy and dy.get("count"):
                    per.append("%d: %d" % (y, dy["count"]))
            out("    pothole rows per year (%s): %s" % (df, ", ".join(per) if per else "none found"))
        done = True
        break
    if not done:
        out("    no text field with the word pothole found (checked: %s)" % ", ".join(strs[:6]))


def socrata_find(domain, q):
    st, body = get("https://api.us.socrata.com/api/catalog/v1", {"domains": domain, "search_context": domain, "q": q, "limit": 15})
    if st != 200:
        out("  %s catalog -> %s" % (domain, st if st else body[:100]))
        return []
    try:
        res = json.loads(body).get("results", [])
    except Exception:
        out("  %s catalog -> not JSON" % domain)
        return []
    found = []
    for r in res:
        rs = r.get("resource", {})
        md = r.get("metadata", {})
        out("  %s | id %s | %s | updated %s | licence %s" % (rs.get("name"), rs.get("id"), rs.get("type"), str(rs.get("updatedAt"))[:10], md.get("license") or "-"))
        found.append((rs.get("name") or "", rs.get("id"), rs.get("type")))
    return found


def soda_pothole(domain, ds_id):
    st, body = get("https://%s/api/views/%s.json" % (domain, ds_id))
    if st != 200:
        out("    view %s -> %s" % (ds_id, st))
        return
    try:
        v = json.loads(body)
    except Exception:
        return
    lic = v.get("license") or {}
    out("    licence: %s %s" % (lic.get("name") or v.get("licenseId") or "none stated", lic.get("termsLink") or ""))
    cols = v.get("columns") or []
    tcols = [x["fieldName"] for x in cols if x.get("dataTypeName") == "text" and TYPE_COLS.search(x.get("fieldName", ""))]
    dcols = [x["fieldName"] for x in cols if x.get("dataTypeName") in ("calendar_date", "date", "floating_timestamp")]
    dcols.sort(key=lambda n: (0 if DATE_PREF.search(n) else 1))
    out("    text fields tried: %s; date fields: %s" % (tcols[:6], dcols[:4]))
    base = "https://%s/resource/%s.json" % (domain, ds_id)
    for tc in tcols[:6]:
        w = "upper(%s) like '%%POTHOLE%%' OR upper(%s) like '%%POT HOLE%%'" % (tc, tc)
        st, body = get(base, {"$select": "count(*)", "$where": w})
        try:
            n = int(json.loads(body)[0]["count"]) if st == 200 else 0
        except Exception:
            n = 0
        if not n:
            continue
        out("    field %s: %d rows mention pothole" % (tc, n))
        if dcols:
            st, body = get(base, {"$select": "date_extract_y(%s) as y, count(*) as n" % dcols[0], "$where": w, "$group": "y", "$order": "y"})
            try:
                rows = json.loads(body) if st == 200 else []
                out("    per year (%s): %s" % (dcols[0], ", ".join("%s: %s" % (r.get("y"), r.get("n")) for r in rows)))
            except Exception:
                out("    per year: could not read")
        return
    out("    no pothole rows found in the text fields tried")


def arcgis_online_search(query, n=10):
    d, note = gj("https://www.arcgis.com/sharing/rest/search", {"q": query, "num": n})
    if d is None:
        out("  search '%s' -> %s" % (query, note))
        return []
    res = d.get("results", [])
    for r in res:
        out("  %s | %s | owner %s | %s" % (r.get("title"), r.get("type"), r.get("owner"), (r.get("url") or "")[:110]))
    return res


def part_a():
    head("A", "Memphis 311: pothole requests per year, dates, terms")
    for u in ("https://maps.memphistn.gov/mapping/rest/services/OPM/COM_311_REQUESTS_OPM/MapServer/0",
              "https://maps.memphistn.gov/mapping/rest/services/PublicWorks/StreetMaint_Services_Admin_PROD/MapServer/0",
              "https://maps.memphistn.gov/hosted/rest/services/SyncServices/PW_PM_Sync_Services/MapServer/1",
              "https://311.memphistn.gov/server/rest/services/311/311_Request_Map_PROD/FeatureServer/0"):
        arcgis_profile(u)
        out("")
    for u in ("https://data.memphistn.gov/", "https://www.memphistn.gov/open-data/"):
        st, body = get(u)
        out("  %s -> %s %s" % (u, st, clean(body, 100) if st == 200 else ""))


def part_b():
    head("B", "Open-data portals (Socrata catalog): 311 and pothole datasets")
    for dom in ("data.kcmo.org", "data.nashville.gov", "data.memphistn.gov", "data.okc.gov", "data.cityoftulsa.org"):
        out("")
        out("-- %s" % dom)
        found = socrata_find(dom, "311 service requests")
        found += [f for f in socrata_find(dom, "pothole") if f not in found]
        shown = 0
        for name, ds_id, typ in found:
            if shown >= 3 or typ != "dataset" or not re.search(r"311|pothole|service request|street", name, re.I):
                continue
            out("  CHECK %s (%s)" % (name, ds_id))
            soda_pothole(dom, ds_id)
            shown += 1


def part_c():
    head("C", "ArcGIS Online: DC 311 and Louisville 311")
    for q in ("311 City Service Requests dcgis", "Louisville Metro KY 311 Service Requests"):
        out("")
        out("-- search: %s" % q)
        res = arcgis_online_search(q, 8)
        shown = 0
        for r in res:
            url = r.get("url") or ""
            if shown >= 2 or r.get("type") not in ("Feature Service", "Map Service") or not url:
                continue
            if not re.search(r"311|service.?request", (r.get("title") or "") + url, re.I):
                continue
            svc, _ = gj(url)
            layers = (svc or {}).get("layers") or [{"id": 0, "name": r.get("title")}]
            for l in layers[:3]:
                if re.search(r"311|request", l.get("name", ""), re.I):
                    arcgis_profile("%s/%s" % (url, l["id"]))
                    shown += 1
                    break


def part_d():
    head("D", "ARDOT portal: traffic counts (Arkansas)")
    for root in ("https://gis.ardot.gov/arcgis/rest/services", "https://gis.ardot.gov/server/rest/services"):
        out("  root %s" % root)
        explore(root, ["traffic", "adt", "aadt", "count", "volume"], box=c.LR_BOX, show_all=True, max_layers=3)
    out("  portal search:")
    d, note = gj("https://gis.ardot.gov/portal/sharing/rest/search", {"q": "traffic", "num": 20})
    if d is None:
        out("    -> %s" % note)
    else:
        for r in d.get("results", []):
            out("    %s | %s | access %s | %s" % (r.get("title"), r.get("type"), r.get("access"), (r.get("url") or "")[:100]))


def part_e():
    head("E", "Naperville and counties: permits, resurfacing, improvement program")
    for q in ("Naperville right of way permit", "Naperville resurfacing", "Naperville pavement", "Kane County pavement condition",
              "Will County road construction", "DuPage County resurfacing"):
        out("")
        out("-- search: %s" % q)
        arcgis_online_search(q, 6)
    out("")
    out("-- IDOT Annual Highway Improvement Program (open service found in round 1)")
    svc = "https://services2.arcgis.com/aIrBD8yn1TDTEXoz/ArcGIS/rest/services/Annual_Highway_Improvement_Program/FeatureServer"
    d, note = gj(svc)
    if d is None:
        out("  -> %s" % note)
        return
    out("  copyright: %s | description: %s" % (clean(d.get("copyrightText"), 120), clean(d.get("serviceDescription") or d.get("description"), 200)))
    for l in (d.get("layers") or [])[:3]:
        layer_report("%s/%s" % (svc, l["id"]), NAPERVILLE_BOX, scan=False)


def main():
    out("Dataset check round 2. User-Agent: " + c.UA)
    for fn in (part_a, part_b, part_c, part_d, part_e):
        try:
            fn()
        except Exception as e:
            out("  part %s crashed: %r" % (fn.__name__, e))
    out("")
    out("Done. Paste this output back, or send backend\\dataset_check_round2.log")
    with open(os.path.join(c.ROOT, "backend", "dataset_check_round2.log"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(c._log))


if __name__ == "__main__":
    main()
