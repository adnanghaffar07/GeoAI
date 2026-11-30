"""Arkansas research check (read-only). Tests 1-7 of arkansas-data-research-plan.md.

Run on the laptop: scripts\\arkansas-research-check.bat
Only reads public pages and services. A token or 403 answer is reported as a
block and is not worked around. Writes a log to backend\\arkansas_research_check.log.
"""
import io
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LOG = os.path.join(ROOT, "backend", "arkansas_research_check.log")
EMAIL = os.environ.get("FORECAST_CONTACT_EMAIL", "contact-not-set")
UA = "GeoInfraLens-forecast-research/0.1 (%s)" % EMAIL
TIMEOUT = 40
LR_BOX = (-92.45, 34.65, -92.15, 34.85)   # Little Rock
FAY_BOX = (-94.30, 36.00, -94.05, 36.15)  # Fayetteville
WORDS = re.compile(r"pothole|pot hole|street repair|pavement|road repair", re.I)

_log = []


def out(msg=""):
    print(msg)
    _log.append(str(msg))


def get(url, params=None, raw=False):
    """Return (status, body) or (None, error text). Never raises."""
    if params:
        url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            body = r.read()
            return r.status, (body if raw else body.decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:  # network, DNS, timeout
        return None, str(e)


def gj(url, params=None):
    """JSON get. Returns (data, note). note is a block message when blocked."""
    p = dict(params or {})
    p.setdefault("f", "json")
    st, body = get(url, p)
    if st is None:
        return None, "no answer: %s" % body
    if st in (401, 403):
        return None, "HTTP %s = a block; not worked around" % st
    if st != 200:
        return None, "HTTP %s" % st
    try:
        data = json.loads(body)
    except Exception:
        return None, "not JSON (first 80 chars: %r)" % body[:80]
    if isinstance(data, dict) and "error" in data:
        err = data["error"] or {}
        code = err.get("code")
        if code in (498, 499, 401, 403):
            return None, "code %s token/permission = a block; not worked around" % code
        return None, "service error %s %s" % (code, err.get("message"))
    return data, ""


def head(n, title):
    out("")
    out("=" * 70)
    out("TEST %s: %s" % (n, title))
    out("=" * 70)


# ---------- ArcGIS helpers ----------
def walk(root, max_services=400):
    """List services under an ArcGIS REST root (folders one level deep)."""
    data, note = gj(root)
    if data is None:
        out("  root %s -> %s" % (root, note))
        return []
    found = []
    for s in data.get("services", []):
        found.append((s["name"], s["type"]))
    for folder in data.get("folders", []):
        d2, n2 = gj(root + "/" + folder)
        if d2 is None:
            out("  folder %s -> %s" % (folder, n2))
            continue
        for s in d2.get("services", []):
            found.append((s["name"], s["type"]))
    return found[:max_services]


def box_geom(box):
    return json.dumps({"xmin": box[0], "ymin": box[1], "xmax": box[2], "ymax": box[3],
                       "spatialReference": {"wkid": 4326}})


def layer_report(layer_url, box=None, scan=True):
    meta, note = gj(layer_url)
    if meta is None:
        out("    layer %s -> %s" % (layer_url, note))
        return
    fields = meta.get("fields") or []
    out("    LAYER %s  (%s)" % (meta.get("name"), layer_url))
    out("    fields: " + ", ".join("%s[%s]" % (f["name"], f["type"].replace("esriFieldType", "")) for f in fields))
    q = layer_url + "/query"
    base = {"where": "1=1", "returnGeometry": "false"}
    if box:
        base.update({"geometry": box_geom(box), "geometryType": "esriGeometryEnvelope",
                     "inSR": "4326", "spatialRel": "esriSpatialRelIntersects"})
    d, note = gj(q, dict(base, returnCountOnly="true"))
    if d is None:
        out("    count: %s" % note)
        return
    out("    rows%s: %s" % (" in box" if box else "", d.get("count")))
    d, note = gj(q, dict(base, outFields="*", resultRecordCount=2))
    if d:
        for ft in d.get("features", []):
            out("    sample: " + json.dumps(ft.get("attributes"), default=str)[:400])
    for f in fields:
        if f["type"] == "esriFieldTypeDate":
            stats = json.dumps([
                {"statisticType": "min", "onStatisticField": f["name"], "outStatisticFieldName": "mn"},
                {"statisticType": "max", "onStatisticField": f["name"], "outStatisticFieldName": "mx"}])
            d, _ = gj(q, dict(base, outStatistics=stats))
            if d and d.get("features"):
                a = d["features"][0]["attributes"]
                out("    dates %s: %s -> %s (ms since 1970: %s -> %s)" % (f["name"], a.get("mn"), a.get("mx"), a.get("mn"), a.get("mx")))
            break
    if scan:
        d, _ = gj(q, dict(base, outFields="*", resultRecordCount=2000))
        if d:
            rows = [ft.get("attributes", {}) for ft in d.get("features", [])]
            hit = sum(1 for r in rows if any(isinstance(v, str) and WORDS.search(v) for v in r.values()))
            out("    pothole/street-repair words in first %d rows: %d" % (len(rows), hit))


def explore(root, keywords, box=None, show_all=True, max_layers=6):
    svcs = walk(root)
    out("  %d services found at %s" % (len(svcs), root))
    if show_all:
        out("  names: " + "; ".join("%s(%s)" % (n, t.replace("Server", "")) for n, t in svcs))
    kw = re.compile("|".join(keywords), re.I)
    shown = 0
    for name, typ in svcs:
        if not kw.search(name) or typ not in ("MapServer", "FeatureServer"):
            continue
        svc_url = "%s/%s/%s" % (root, name, typ)
        d, note = gj(svc_url)
        if d is None:
            out("  service %s -> %s" % (name, note))
            continue
        layers = d.get("layers", [])
        out("  SERVICE %s: %d layers: %s" % (name, len(layers), "; ".join("%s=%s" % (l["id"], l["name"]) for l in layers[:30])))
        for l in layers:
            if kw.search(l["name"]) and shown < max_layers:
                layer_report("%s/%s" % (svc_url, l["id"]), box)
                shown += 1
    if shown == 0:
        out("  no layer matched %s" % keywords)


# ---------- tests ----------
def test1():
    head(1, "Little Rock 311 on data.littlerock.gov")
    cat, note = gj("https://api.us.socrata.com/api/catalog/v1",
                   {"domains": "data.littlerock.gov", "search_context": "data.littlerock.gov",
                    "q": "311", "limit": 10})
    if cat is None:
        out("  Socrata catalog: %s" % note)
        st, body = get("https://data.littlerock.gov/")
        out("  portal home page status: %s" % st)
        return
    res = cat.get("results", [])
    out("  catalog results: %d" % len(res))
    for r in res:
        res_ = r.get("resource", {})
        out("   - %s | id %s | updated %s" % (res_.get("name"), res_.get("id"), res_.get("updatedAt")))
    for r in res:
        res_ = r.get("resource", {})
        if not re.search(r"311|service request", res_.get("name", ""), re.I):
            continue
        ds = res_.get("id")
        out("  DATASET %s (%s)" % (res_.get("name"), ds))
        out("  columns: " + ", ".join(res_.get("columns_name", [])))
        base = "https://data.littlerock.gov/resource/%s.json" % ds
        st, body = get(base, {"$select": "count(*)"})
        out("  row count answer: %s %s" % (st, body[:100]))
        st, body = get(base, {"$limit": 5000})
        if st == 200:
            try:
                rows = json.loads(body)
            except Exception:
                rows = []
            hit = [x for x in rows if any(isinstance(v, str) and WORDS.search(v) for v in x.values())]
            out("  first %d rows: %d mention pothole/street repair" % (len(rows), len(hit)))
            for x in rows[:2]:
                out("  sample: " + json.dumps(x)[:400])
            for x in hit[:2]:
                out("  pothole sample: " + json.dumps(x)[:400])
        else:
            out("  rows answer: HTTP %s" % st)
        break


def test2():
    head(2, "Fayetteville work-request and sidewalk layers")
    for root in ("https://maps.fayetteville-ar.gov/arcgis/rest/services",
                 "https://maps.fayetteville-ar.gov/server/rest/services"):
        svcs = walk(root)
        if svcs:
            explore(root, ["work request", "workrequest", "sidewalk", "request", "pothole", "street"], FAY_BOX)
            return
    out("  no ArcGIS root answered (see lines above)")


def test3():
    head(3, "Rogers GIS (Rogers, Bentonville, Lowell) and ORT bus layers")
    for root in ("https://gis.rogersar.gov/gis/rest/services",
                 "https://maps.rogersar.gov/server/rest/services"):
        out("  root: " + root)
        explore(root, ["request", "work", "order", "pothole", "street", "cityworks", "ORT", "transit"], None, True, 4)


def test4():
    head(4, "Conway ArcGIS services")
    explore("https://data.conwayarkansas.gov/arcgis/rest/services",
            ["request", "work", "pothole", "street", "road", "pavement"], None, True, 4)


def find_links(page):
    st, body = get(page)
    if st != 200:
        out("  page %s -> %s" % (page, st if st else body))
        return []
    links = re.findall(r'href=["\']([^"\']+)["\']', body)
    keep = [urllib.parse.urljoin(page, l) for l in links if re.search(r"gtfs|google_transit|\.zip", l, re.I)]
    return list(dict.fromkeys(keep))


def test5():
    head(5, "GTFS bus feeds (Rock Region Metro, Ozark Regional Transit)")
    pages = ["https://www.rrmetro.org/", "https://www.rrmetro.org/developers/",
             "https://www.ozark.org/", "https://www.ozark.org/developers/",
             "https://razorbacktransit.uark.edu/"]
    cands = []
    for p in pages:
        ls = find_links(p)
        out("  %s -> %d gtfs/zip links" % (p, len(ls)))
        for l in ls[:5]:
            out("     " + l)
        cands += ls
    done = 0
    for url in list(dict.fromkeys(cands))[:6]:
        st, body = get(url, raw=True)
        if st != 200 or not body[:2] == b"PK":
            out("  %s -> status %s (not a zip)" % (url, st))
            continue
        try:
            z = zipfile.ZipFile(io.BytesIO(body))
            names = z.namelist()
            out("  GTFS zip %s: %d bytes, files: %s" % (url, len(body), ", ".join(names)))
            out("    has routes.txt: %s  shapes.txt: %s" % ("routes.txt" in names, "shapes.txt" in names))
            done += 1
        except Exception as e:
            out("  %s bad zip: %s" % (url, e))
    if not done:
        out("  no feed downloaded. Next: check each agency's site for a 'developers' or GTFS page by hand.")


def test6():
    head(6, "Arkansas GIS Office centerlines (owner / surface fields), Little Rock box")
    root = "https://gis.arkansas.gov/arcgis/rest/services"
    svcs = []
    for folder in ("FEATURESERVICES", ""):
        base = root + ("/" + folder if folder else "")
        d, note = gj(base)
        if d is None:
            out("  %s -> %s" % (base, note))
            continue
        for s in d.get("services", []):
            svcs.append((base, s["name"], s["type"]))
    out("  services seen: " + "; ".join("%s(%s)" % (n, t) for _, n, t in svcs[:60]))
    for base, name, typ in svcs:
        if typ == "FeatureServer" and re.search(r"transport", name, re.I):
            svc = "%s/%s/%s" % (base, name.split("/")[-1], typ)
            d, note = gj(svc)
            if d is None:
                out("  %s -> %s" % (svc, note))
                continue
            for l in d.get("layers", []):
                if re.search(r"centerline|road", l["name"], re.I):
                    layer_report("%s/%s" % (svc, l["id"]), LR_BOX, scan=False)
            return
    out("  no Transportation FeatureServer found")


def test7():
    head(7, "FHWA MyStreet Arkansas_Urban centerlines, Little Rock box")
    layer_report("https://geo.dot.gov/server/rest/services/MyStreet/Arkansas_Urban/MapServer/1", LR_BOX, scan=False)


def main():
    out("Arkansas research check (read-only). User-Agent: " + UA)
    for t in (test1, test2, test3, test4, test5, test6, test7):
        try:
            t()
        except Exception as e:
            out("  test crashed: %r (continuing)" % e)
    out("")
    out("Done. Paste this output back, or send backend\\arkansas_research_check.log")
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "w", encoding="utf-8") as fh:
            fh.write("\n".join(_log))
    except Exception as e:
        print("could not write log: %r" % e)


if __name__ == "__main__":
    main()
