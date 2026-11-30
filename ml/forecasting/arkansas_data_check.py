"""Step-by-step, read-only check: what pothole / 311 report data exists for Arkansas cities?

A. Little Rock open data portal (data.littlerock.gov, Socrata): list datasets, find 311 ones, look inside.
B. Fayetteville ArcGIS server: any request layers?
C. SeeClickFix (Fort Smith, Bentonville, Fayetteville, Conway, Jonesboro, Little Rock): pothole counts and date range per city box.
Prints every step as it runs. Downloads only counts and a few sample rows. Saves nothing except the log the .ps1 writes.
"""
import json
import sys
import time

import requests

import os

# Windows consoles use an old code page and crash on some characters in city titles; show a "?" instead.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

S = requests.Session()
# Same name the forecasting pipeline gives itself when it reads SeeClickFix and the other portals.
_contact = os.environ.get("FORECAST_CONTACT_EMAIL", "").strip()
S.headers["User-Agent"] = "GeoInfraLens-forecast-research/0.1" + (f" ({_contact})" if _contact else "")
RESULTS = []


def say(text=""):
    print(text, flush=True)


def get(name, url, timeout=60, **params):
    say(f"\n[{len(RESULTS) + 1}] {name}")
    say(f"    {url}  {params if params else ''}")
    start = time.time()
    try:
        r = S.get(url, params=params, timeout=timeout)
        secs = time.time() - start
        if r.status_code != 200:
            note = f"HTTP {r.status_code}: {r.text[:150]!r}"
            say(f"    FAIL after {secs:.1f}s -> {note}")
            RESULTS.append((name, False, note))
            return None
        say(f"    OK in {secs:.1f}s ({len(r.content):,} bytes)")
        RESULTS.append((name, True, f"{secs:.1f}s"))
        try:
            return r.json()
        except ValueError:
            note = f"not JSON: {r.text[:100]!r}"
            say(f"    NOTE {note}")
            return None
    except Exception as e:  # noqa: BLE001
        note = f"{type(e).__name__}: {str(e)[:150]}"
        say(f"    FAIL after {time.time() - start:.1f}s -> {note}")
        RESULTS.append((name, False, note))
        return None


say("ARKANSAS DATA CHECK  (each step prints as it runs; about 2-4 minutes)")

# ---------------------------------------------------------------- A. Little Rock
say("\n===== A1. Little Rock: the city's own ArcGIS server and portal (maps.littlerock.gov) =====")
LRM = "https://maps.littlerock.gov"
root = get("ArcGIS server: list of services", f"{LRM}/server/rest/services", f="json")
if root:
    say(f"    folders: {root.get('folders')}")
    for s in root.get("services", [])[:60]:
        say(f"      {s.get('name')} ({s.get('type')})")
    for folder in root.get("folders", []):
        if any(w in folder.lower() for w in ("311", "public", "street", "open", "service", "transport", "data")):
            d = get(f"Folder {folder}", f"{LRM}/server/rest/services/{folder}", f="json")
            if d:
                for s in d.get("services", [])[:40]:
                    say(f"      {s.get('name')} ({s.get('type')})")
found = get("Portal search for 311 / pothole items", f"{LRM}/portal/sharing/rest/search", q="311 OR pothole OR \"service request\"", f="json", num=30)
if found:
    say(f"    {found.get('total')} items found:")
    for item in found.get("results", []):
        if "indoors" in str(item.get("title", "")).lower():
            continue
        say(f"      {item.get('id')}  {item.get('title')}  ({item.get('type')}, modified {item.get('modified')})")
        if item.get("url"):
            say(f"         {item.get('url')}")

say("\n===== A2. Little Rock: the older Socrata portals (they may have moved or closed) =====")
for host in ("https://data.littlerockar.gov", "https://311data.littlerockar.gov", "https://data.littlerock.gov"):
    v = get(f"Dataset list on {host}", f"{host}/api/views.json", limit=50)
    if isinstance(v, list):
        say(f"    {len(v)} datasets; names: {[str(x.get('name')) for x in v][:30]}")
LR = "https://data.littlerock.gov"
views = None
cands = []
if isinstance(views, list):
    say(f"    {len(views)} datasets listed. Those mentioning 311 / pothole / street / request:")
    for v in views:
        name = str(v.get("name"))
        low = name.lower()
        if any(w in low for w in ("311", "pothole", "street", "request", "work order", "road")):
            upd = v.get("rowsUpdatedAt") or v.get("viewLastModified")
            say(f"      {v.get('id')}  {name}  (rows updated: {upd})")
            cands.append(v)
else:
    cat = get("Catalog search (other route)", "https://api.us.socrata.com/api/catalog/v1", domains="data.littlerock.gov", q="311", limit=20)
    if cat and cat.get("results"):
        for item in cat["results"]:
            res = item.get("resource", {})
            say(f"      {res.get('id')}  {res.get('name')}  (data updated: {res.get('data_updated_at')})")
            cands.append({"id": res.get("id"), "name": res.get("name")})

for v in cands[:4]:
    vid = v.get("id")
    meta = get(f"Dataset description: {v.get('name')}", f"{LR}/api/views/{vid}.json")
    if not meta:
        continue
    cols = [(c.get("fieldName"), c.get("dataTypeName")) for c in meta.get("columns", [])]
    say(f"    licence: {meta.get('license') or meta.get('licenseId')}  |  rows updated (unix): {meta.get('rowsUpdatedAt')}")
    say(f"    {len(cols)} columns: {cols[:40]}")
    sample = get("3 sample rows", f"{LR}/resource/{vid}.json", **{"$limit": 3})
    if sample:
        for row in sample:
            say("    " + json.dumps(row)[:500])
    d = get("Total rows", f"{LR}/resource/{vid}.json", **{"$select": "count(*) as n"})
    if d:
        say(f"    total rows: {d[0].get('n')}")
    d = get("Rows mentioning 'pothole' (text search)", f"{LR}/resource/{vid}.json", **{"$select": "count(*) as n", "$q": "pothole"})
    if d:
        say(f"    pothole rows: {d[0].get('n')}")
    for col, typ in cols:
        if typ in ("calendar_date", "floating_timestamp", "fixed_timestamp") and col:
            d = get(f"Date range of {col}", f"{LR}/resource/{vid}.json", **{"$select": f"min({col}) as first, max({col}) as last"})
            if d:
                say(f"    {col}: first {d[0].get('first')}  last {d[0].get('last')}")
            break

# ---------------------------------------------------------------- B. Fayetteville
say("\n===== B. Fayetteville (maps.fayetteville-ar.gov) =====")
FA = "https://maps.fayetteville-ar.gov/server/rest/services"
root = get("List of services", FA, f="json")
folders = []
if root:
    folders = root.get("folders", [])
    say(f"    folders: {folders}")
    for s in root.get("services", []):
        say(f"      {s.get('name')} ({s.get('type')})")
for folder in [f for f in folders if f.lower() in ("engineering", "transportation", "publicworks", "public_works", "streets")][:3]:
    d = get(f"Folder {folder}", f"{FA}/{folder}", f="json")
    if d:
        for s in d.get("services", []):
            say(f"      {s.get('name')} ({s.get('type')})")

say("\n    Pavement condition layers (not reports, but good for Level 1):")
for svc in ("Engineering/Pavement_Management", "Current_PCI"):
    d = get(f"Fayetteville {svc}: layers", f"{FA}/{svc}/MapServer", f="json")
    if d:
        say(f"    layers: {[(l.get('id'), l.get('name')) for l in (d.get('layers') or [])]}")
        wanted = [l for l in (d.get("layers") or []) if any(w in str(l.get("name", "")).lower() for w in ("pci", "rehab", "pavement condition", "overlay", "resurf"))]
        for layer in (wanted or (d.get("layers") or []))[:4]:
            lid = layer.get("id")
            info = get(f"{svc} layer {lid} ({layer.get('name')}): fields", f"{FA}/{svc}/MapServer/{lid}", f="json")
            if info:
                say(f"    fields: {[f.get('name') for f in (info.get('fields') or [])][:30]}")
                cnt = get(f"{svc} layer {lid}: count", f"{FA}/{svc}/MapServer/{lid}/query", where="1=1", returnCountOnly="true", f="json")
                if cnt:
                    say(f"    features: {cnt.get('count')}")

# ---------------------------------------------------------------- C. SeeClickFix
say("\n===== C. SeeClickFix potholes per city box =====")
SCF = "https://seeclickfix.com/api/v2/issues"
CITIES = {
    "Little Rock": (34.60, -92.50, 34.85, -92.15),
    "Fort Smith": (35.25, -94.50, 35.50, -94.30),
    "Fayetteville": (36.00, -94.30, 36.15, -94.05),
    "Bentonville": (36.30, -94.30, 36.42, -94.15),
    "Conway": (35.02, -92.55, 35.15, -92.35),
    "Jonesboro": (35.78, -90.80, 35.88, -90.60),
}
for city, (a, b, c, d_) in CITIES.items():
    base = {"min_lat": a, "min_lng": b, "max_lat": c, "max_lng": d_, "search": "pothole", "status": "open,acknowledged,closed,archived", "per_page": 1}
    first = get(f"{city}: pothole reports, oldest", SCF, sort="created_at", sort_direction="ASC", **base)
    if first and first.get("metadata"):
        total = first["metadata"].get("pagination", {}).get("entries")
        oldest = (first.get("issues") or [{}])[0].get("created_at")
        say(f"    {city}: {total} reports found. Oldest: {oldest}")
        last = get(f"{city}: newest", SCF, sort="created_at", sort_direction="DESC", **base)
        if last and last.get("issues"):
            say(f"    newest: {last['issues'][0].get('created_at')}")
        time.sleep(1)

say("\n===== SUMMARY =====")
fails = [r for r in RESULTS if not r[1]]
say(f"{len(RESULTS) - len(fails)} steps OK, {len(fails)} failed.")
for name, ok, note in RESULTS:
    say(f"  {'OK  ' if ok else 'FAIL'}  {name}  {'' if ok else '-> ' + note}")
say("")
say("READING: we want one city with pothole reports that have a date and a location, going back at least 2 years, with a few thousand reports.")
say("Send Claude this whole text.")
sys.stdout.flush()
