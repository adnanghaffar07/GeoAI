"""Arkansas research check, round 2 (read-only). Targets what round 1 found.

Run: scripts\\arkansas-research-check2.bat. Log: backend\\arkansas_research_check2.log
A token or 403 answer is a block and is not worked around.
"""
import csv
import io
import json
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arkansas_research_check as c  # noqa: E402
from arkansas_research_check import FAY_BOX, LR_BOX, box_geom, get, gj, head, layer_report, out  # noqa: E402

FAY = "https://maps.fayetteville-ar.gov/server/rest/services"
CONWAY = "https://data.conwayarkansas.gov/arcgis/rest/services"
LAYERWORDS = re.compile(r"request|work|pavement|pci|pothole|street|maint|repair|overlay|condition", re.I)


def value_counts(layer_url, field, box=None, top=12):
    base = {"where": "1=1", "returnGeometry": "false"}
    if box:
        base.update({"geometry": box_geom(box), "geometryType": "esriGeometryEnvelope",
                     "inSR": "4326", "spatialRel": "esriSpatialRelIntersects"})
    stats = json.dumps([{"statisticType": "count", "onStatisticField": field, "outStatisticFieldName": "n"}])
    d, note = gj(layer_url + "/query", dict(base, outStatistics=stats, groupByFieldsForStatistics=field))
    if d is None:
        out("    %s values: %s" % (field, note))
        return
    rows = [(f["attributes"].get(field), f["attributes"].get("n")) for f in d.get("features", [])]
    rows.sort(key=lambda r: -(r[1] or 0))
    out("    %s values: %s" % (field, "; ".join("%r=%s" % r for r in rows[:top])))


def service_layers(root, name, typ="MapServer", limit=4):
    svc = "%s/%s/%s" % (root, name, typ)
    d, note = gj(svc)
    if d is None:
        out("  %s -> %s" % (name, note))
        return
    layers = d.get("layers") or []
    out("  SERVICE %s: %s" % (name, "; ".join("%s=%s" % (l["id"], l["name"]) for l in layers[:25])))
    n = 0
    for l in layers:
        if LAYERWORDS.search(l["name"]) and n < limit:
            layer_report("%s/%s" % (svc, l["id"]), None, scan=True)
            n += 1


def a_conway():
    head("A", "Conway potholes, streets and pavement")
    layer_report(CONWAY + "/streets/Potholes/MapServer/0", None, scan=True)
    layer_report(CONWAY + "/streets/PMI/MapServer/4", None, scan=False)
    layer_report(CONWAY + "/streets/Streets/MapServer/0", None, scan=False)


def b_fayetteville():
    head("B", "Fayetteville engineering, pavement and work-order services")
    for name in ("Engineering/Sidewalk_Maintenance_Requests", "Engineering/Pavement_Management",
                 "Current_PCI", "IT/Pavement_Information", "CentralSquare/EAM_Transportation",
                 "Transportation/Transportation_EDIT", "City_Maintenance", "Infrastructure"):
        service_layers(FAY, name)


def c_values():
    head("C", "Value counts: surface, owner, traffic bands")
    out("  Arkansas centerlines (ACF), Little Rock box")
    acf = "https://gis.arkansas.gov/arcgis/rest/services/FEATURESERVICES/Transportation/FeatureServer/18"
    for f in ("rd_surftyp", "rd_class", "city_l"):
        value_counts(acf, f, LR_BOX)
    out("  Fayetteville Major_Streets")
    fs = FAY + "/Major_Streets__No_Label/MapServer/0"
    for f in ("RD_SURFTYP", "MAINTOWNER", "FUNC_CLASS"):
        value_counts(fs, f, FAY_BOX)
    out("  FHWA Arkansas_Urban")
    fh = "https://geo.dot.gov/server/rest/services/MyStreet/Arkansas_Urban/MapServer/1"
    for label, box in (("Little Rock", LR_BOX), ("Fayetteville", FAY_BOX)):
        out("  box: " + label)
        for f in ("AADT_LVL", "SPEED_LIMIT", "LANE_LVL"):
            value_counts(fh, f, box)


def d_little_rock():
    head("D", "Little Rock 311: find where the data lives now")
    st, body = get("https://data.littlerock.gov/")
    out("  home page status: %s, %d chars" % (st, len(body) if st == 200 else 0))
    if st == 200:
        links = re.findall(r'href=["\']([^"\']+)["\']', body)
        keep = [l for l in dict.fromkeys(links) if re.search(r"311|service|request|dataset|hub|arcgis|socrata|opendata", l, re.I)]
        out("  links: " + " | ".join(keep[:30]))
        m = re.search(r"<title>(.*?)</title>", body, re.S | re.I)
        out("  title: %s" % (m.group(1).strip() if m else None))
    for url in ("https://data.littlerock.gov/api/views?limit=20",
                "https://data.littlerock.gov/api/catalog/v1?q=311&limit=10",
                "https://data.littlerock.gov/api/v2/catalog/datasets?q=311&rows=10",
                "https://data.littlerock.gov/api/search/v1/collections/all/items?q=311&limit=10"):
        st, body = get(url)
        out("  %s -> %s %s" % (url, st, body[:200].replace("\n", " ") if st == 200 else ""))
    d, note = gj("https://www.arcgis.com/sharing/rest/search", {"q": "Little Rock 311 service requests", "num": 10})
    if d:
        for r in d.get("results", []):
            out("  ArcGIS Online: %s | %s | owner %s | %s" % (r.get("title"), r.get("type"), r.get("owner"), r.get("url")))
    else:
        out("  ArcGIS Online search: %s" % note)


def e_rogers_ort():
    head("E", "Rogers: Ozark Regional Transit route and stop layers")
    for i in (75, 76):
        layer_report("https://gis.rogersar.gov/gis/rest/services/Base_Layers/MapServer/%d" % i, None, scan=False)


def f_gtfs():
    head("F", "GTFS feeds for Arkansas via the Mobility Database catalog")
    st, body = get("https://files.mobilitydatabase.org/feeds_v2.csv")
    if st != 200:
        out("  catalog not reachable: %s" % (st if st else body))
        return
    rows = list(csv.DictReader(io.StringIO(body)))
    hits = [r for r in rows if r.get("data_type") == "gtfs" and
            (r.get("location.subdivision_name") or "").lower() == "arkansas"]
    out("  %d Arkansas GTFS feeds in catalog" % len(hits))
    for r in hits:
        out("   - %s | %s | %s | status %s" % (r.get("provider"), r.get("location.municipality"),
                                              r.get("urls.direct_download"), r.get("status")))
    for r in hits[:8]:
        url = r.get("urls.direct_download")
        if not url:
            continue
        st, raw = get(url, raw=True)
        if st != 200 or raw[:2] != b"PK":
            out("  %s -> status %s (not a zip)" % (url, st))
            continue
        try:
            names = zipfile.ZipFile(io.BytesIO(raw)).namelist()
            out("  GTFS %s: %d bytes; routes.txt=%s shapes.txt=%s" % (r.get("provider"), len(raw), "routes.txt" in names, "shapes.txt" in names))
        except Exception as e:
            out("  %s bad zip: %s" % (url, e))


def main():
    out("Arkansas research check round 2 (read-only). User-Agent: " + c.UA)
    for t in (a_conway, b_fayetteville, c_values, d_little_rock, e_rogers_ort, f_gtfs):
        try:
            t()
        except Exception as e:
            out("  test crashed: %r (continuing)" % e)
    out("")
    out("Done. Paste this output back, or send backend\\arkansas_research_check2.log")
    try:
        log = os.path.join(c.ROOT, "backend", "arkansas_research_check2.log")
        os.makedirs(os.path.dirname(log), exist_ok=True)
        with open(log, "w", encoding="utf-8") as fh:
            fh.write("\n".join(c._log))
    except Exception as e:
        print("could not write log: %r" % e)


if __name__ == "__main__":
    main()
