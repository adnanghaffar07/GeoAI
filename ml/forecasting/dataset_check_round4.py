"""Dataset check, round 4 (read-only): follow-up to round 3.

Run: scripts\\dataset-check-round4.bat. Log: backend\\dataset_check_round4.log
Only reads public pages and services. A token or login answer is a block and is not worked around.

Parts:
  A  ARDOT: pavement condition and history layers, and the linear traffic layer (Little Rock, Fayetteville)
  B  Washington DC: every yearly layer (which years exist, pothole rows per year)
  C  Kansas City: the gap between March 2021 and 2024 (the 'Pothole Tracker' views and their data)
  D  Memphis open data hub: licence and terms
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arkansas_research_check as c  # noqa: E402
import dataset_check_round2 as r2  # noqa: E402
import dataset_check_round3 as r3  # noqa: E402
from arkansas_research_check import get, gj, head, out, layer_report  # noqa: E402

ROOT = "https://gis.ardot.gov/referenced/rest/services/"
ARDOT_SERVICES = (
    ("Maintenance_PAV/PPCI_100ft_2024", "FeatureServer"),
    ("Maintenance_PAV/Partial_PCI_2024_100ft", "FeatureServer"),
    ("Maintenance_PAV/PavementHistory_2024", "FeatureServer"),
    ("Maintenance_PAV/DBO_PAVEMENTHISTORY_2024", "FeatureServer"),
    ("Maintenance_PAV/Pavement_Condition_2025", "MapServer"),
    ("Maintenance_PAV/Pavement_Condition_2026", "MapServer"),
    ("Maintenance_PAV/ConditionHistory", "MapServer"),
    ("Maintenance_AM/PCI", "MapServer"),
    ("SIR_TIS/ADTLinear", "FeatureServer"),
)
KC_VIEWS = ("frqd-pm5w", "8jgx-ug66", "4dxf-rxr3")


def part_a():
    head("A", "ARDOT: pavement condition, pavement history, linear traffic")
    for name, typ in ARDOT_SERVICES:
        svc = "%s%s/%s" % (ROOT, name, typ)
        out("")
        out("-- %s (%s)" % (name, typ))
        d, note = gj(svc)
        if d is None:
            out("  -> %s" % note)
            continue
        out("  description: %s | copyright: %s" % (r2.clean(d.get("serviceDescription") or d.get("description"), 250), r2.clean(d.get("copyrightText"), 120)))
        layers = d.get("layers") or []
        out("  layers: " + "; ".join("%s=%s" % (l["id"], l["name"]) for l in layers[:12]))
        for l in layers[:2]:
            lu = "%s/%s" % (svc, l["id"])
            layer_report(lu, c.LR_BOX, scan=False)
            layer_report(lu, c.FAY_BOX, scan=False)


def part_b():
    head("B", "Washington DC: all yearly layers")
    base = r3.DC_BASE.rstrip("/")
    d, note = gj(base)
    if d is None:
        out("  -> %s" % note)
        return
    for l in d.get("layers", []):
        if re.search(r"20\d\d|last 30", l["name"]):
            r3.quick_count("%s/%s" % (base, l["id"]))


def part_c():
    head("C", "Kansas City: views and data between March 2021 and 2024")
    dom = "data.kcmo.org"
    for vid in KC_VIEWS:
        out("")
        st, body = get("https://%s/api/views/%s.json" % (dom, vid))
        if st != 200:
            out("  %s -> %s" % (vid, st))
            continue
        try:
            v = json.loads(body)
        except Exception:
            continue
        out("  %s | %s | viewType %s | displayType %s | rows updated %s" % (vid, v.get("name"), v.get("viewType"), v.get("displayType"), v.get("rowsUpdatedAt")))
        cols = [x.get("fieldName") for x in (v.get("columns") or [])]
        out("    columns: %s" % ", ".join(cols)[:400])
        base = "https://%s/resource/%s.json" % (dom, vid)
        st, body = get(base, {"$select": "count(*)"})
        out("    rows: %s" % (body[:60] if st == 200 else st))
        datecols = [x["fieldName"] for x in (v.get("columns") or []) if x.get("dataTypeName") in ("calendar_date", "floating_timestamp", "date")]
        if datecols:
            st, body = get(base, {"$select": "min(%s) as first, max(%s) as last" % (datecols[0], datecols[0])})
            out("    %s range: %s" % (datecols[0], body[:120] if st == 200 else st))
            st, body = get(base, {"$select": "date_extract_y(%s) as y, count(*) as n" % datecols[0], "$group": "y", "$order": "y"})
            try:
                out("    rows per year: " + ", ".join("%s: %s" % (r.get("y"), r.get("n")) for r in json.loads(body)))
            except Exception:
                out("    rows per year -> %s" % st)
    out("")
    out("  other 311 datasets with 'myKCMO', '2021', '2022' or '2023' in the catalog:")
    seen = set()
    for q in ("myKCMO", "311 2021", "311 2022", "311 2023", "311 requests"):
        st, body = get("https://api.us.socrata.com/api/catalog/v1", {"domains": dom, "search_context": dom, "q": q, "limit": 20})
        try:
            res = json.loads(body).get("results", []) if st == 200 else []
        except Exception:
            res = []
        for r in res:
            rs = r.get("resource", {})
            if rs.get("id") in seen:
                continue
            seen.add(rs.get("id"))
            out("    %s | %s | %s | updated %s" % (rs.get("name"), rs.get("id"), rs.get("type"), str(rs.get("updatedAt"))[:10]))


def part_d():
    head("D", "Memphis open data hub: licence")
    for u in ("https://data.memphistn.gov/api/search/v1/collections/dataset/items?q=311&limit=10",
              "https://data.memphistn.gov/api/search/v1/collections/dataset/items?q=pothole&limit=10"):
        st, body = get(u)
        out("  %s -> %s" % (u, st))
        if st != 200:
            continue
        try:
            for f in json.loads(body).get("features", []):
                p = f.get("properties", {})
                out("    %s | licence %s | type %s | %s" % (p.get("title"), r2.clean(p.get("licenseInfo") or p.get("license"), 120) or "-", p.get("type"), (p.get("url") or "")[:90]))
        except Exception:
            out("    not JSON: %r" % body[:100])


def main():
    out("Dataset check round 4. User-Agent: " + c.UA)
    for fn in (part_a, part_b, part_c, part_d):
        try:
            fn()
        except Exception as e:
            out("  part %s crashed: %r" % (fn.__name__, e))
    out("")
    out("Done. Paste this output back, or send backend\\dataset_check_round4.log")
    with open(os.path.join(c.ROOT, "backend", "dataset_check_round4.log"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(c._log))


if __name__ == "__main__":
    main()
