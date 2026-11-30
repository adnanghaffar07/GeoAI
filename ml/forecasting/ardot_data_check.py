"""Read-only check: are the ARDOT traffic-count and pavement-condition layers open to everyone?

1. Arkansas GIS Office server: list the Transportation layers, find Average Daily Traffic, count rows, sample fields.
2. ARDOT server (gis.ardot.gov): pavement condition (PPCI 100 ft, 2024): does it answer without a token? fields, count.
Prints every step. Downloads only counts and 2 sample rows. Saves nothing except the log the .ps1 writes.
A "Token Required" answer is reported as a block, not worked around.
"""
import json
import os
import sys

import requests

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

S = requests.Session()
_c = os.environ.get("FORECAST_CONTACT_EMAIL", "").strip()
S.headers["User-Agent"] = "GeoInfraLens-forecast-research/0.1" + (f" ({_c})" if _c else "")
# Little Rock / Fayetteville area, lon/lat box
BOX = {"xmin": -94.3, "ymin": 34.6, "xmax": -92.0, "ymax": 36.2, "spatialReference": {"wkid": 4326}}


def say(t=""):
    print(t, flush=True)


def get(url, **params):
    params.setdefault("f", "json")
    say(f"  GET {url}  {({k: v for k, v in params.items() if k != 'f'}) or ''}")
    try:
        r = S.get(url, params=params, timeout=60)
    except Exception as e:  # noqa: BLE001
        say(f"  -> failed: {type(e).__name__}: {e}")
        return None
    say(f"  -> HTTP {r.status_code}")
    try:
        j = r.json()
    except Exception:  # noqa: BLE001
        say(f"  -> not JSON: {r.text[:200]!r}")
        return None
    if isinstance(j, dict) and j.get("error"):
        e = j["error"]
        say(f"  -> server says: code {e.get('code')} {e.get('message')} (a block; not worked around)")
        return None
    return j


def look(base, label, want=None):
    say(f"\n=== {label}\n    {base}")
    root = get(base)
    if not root:
        return
    layers = root.get("layers") or []
    say(f"  layers: {[(l.get('id'), l.get('name')) for l in layers]}")
    for l in layers:
        name = (l.get("name") or "")
        if want and not any(w in name.lower() for w in want):
            continue
        url = f"{base}/{l['id']}"
        say(f"\n  -- layer {l['id']}: {name}")
        info = get(url)
        if not info:
            continue
        say(f"  type {info.get('geometryType')}  maxRecordCount {info.get('maxRecordCount')}  copyright {info.get('copyrightText')!r}")
        say(f"  fields: {[f.get('name') for f in (info.get('fields') or [])]}")
        c = get(f"{url}/query", where="1=1", returnCountOnly="true")
        say(f"  rows statewide: {c.get('count') if c else '?'}")
        c = get(f"{url}/query", geometry=json.dumps(BOX), geometryType="esriGeometryEnvelope",
                inSR=4326, spatialRel="esriSpatialRelIntersects", returnCountOnly="true", where="1=1")
        say(f"  rows in central/NW Arkansas box: {c.get('count') if c else '?'}")
        s = get(f"{url}/query", where="1=1", outFields="*", resultRecordCount=2, returnGeometry="false")
        for ft in (s or {}).get("features", [])[:2]:
            say(f"  sample: {ft.get('attributes')}")


look("https://gis.arkansas.gov/arcgis/rest/services/FEATURESERVICES/Transportation/FeatureServer",
     "A. Arkansas GIS Office: Transportation layers (traffic counts)", want=["traffic", "adt", "road inventory"])
look("https://gis.ardot.gov/hosting/rest/services/Maintenance_PAV/PPCI_100ft_2024/FeatureServer",
     "B. ARDOT pavement condition, 100 ft segments, 2024")
say("\nDone. Send Claude the text above (or backend\\ardot-data-check.log).")
