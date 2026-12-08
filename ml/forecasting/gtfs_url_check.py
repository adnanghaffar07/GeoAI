"""Read-only: which Rock Region Metro GTFS address gives a real zip with shapes.txt? Log: backend\\gtfs-url-check.log"""
import io
import os
import urllib.request
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LOG = os.path.join(ROOT, "backend", "gtfs-url-check.log")
URLS = ["https://rrmetro.org/gtfs.zip", "https://rrmetrotrack.org/gtfs.zip", "http://rrmetro.org/gtfs.zip",
        "http://metroplan.org/maps/transit/google_transit.zip", "https://www.rrmetro.org/gtfs.zip"]
lines = []


def out(m=""):
    print(m)
    lines.append(str(m))


for url in URLS:
    out("")
    out("=== " + url)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (GeoInfraLens-research)"})
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read()
            out("  status %s, type %s, %d bytes, final address %s" % (r.status, r.headers.get("Content-Type"), len(body), r.geturl()))
    except Exception as e:
        out("  failed: %r" % e)
        continue
    out("  starts with: %r" % body[:60])
    try:
        names = zipfile.ZipFile(io.BytesIO(body)).namelist()
        out("  ZIP OK. files: %s" % ", ".join(names))
        out("  has shapes.txt: %s" % ("shapes.txt" in names))
    except Exception as e:
        out("  not a zip: %r" % e)
out("")
out("Done. Send backend\\gtfs-url-check.log")
open(LOG, "w", encoding="utf-8").write("\n".join(lines))
