"""Arkansas research check, round 10: what is behind Little Rock Citizen Connect?

Run: scripts\\arkansas-research-check10.bat. Log: backend\\arkansas_research_check10.log
Read-only. A login, 401/403 or token answer is a block and is not worked around.
"""
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arkansas_research_check as c  # noqa: E402
from arkansas_research_check import get, gj, head, out  # noqa: E402

CC = "https://citizenconnect.littlerock.gov"
HINT = re.compile(r"arcgis|rest/services|feature|mapserver|socrata|resource/|api/|\.json|\.csv|geojson|311|request|cityworks|motorola|tableau|powerbi|carto|mapbox|firebase|graphql", re.I)


def a_page():
    head("A", "Citizen Connect front page")
    st, body = get(CC + "/")
    out("  %s/ -> %s, %d bytes" % (CC, st, len(body) if isinstance(body, str) else 0))
    if st != 200 or not isinstance(body, str):
        return []
    t = re.search(r"<title>(.*?)</title>", body, re.S | re.I)
    out("  title: %s" % (t.group(1).strip()[:100] if t else "-"))
    scripts = sorted(set(re.findall(r'<script[^>]+src="([^"]+)"', body)))
    out("  scripts: %s" % scripts[:20])
    urls = sorted(set(re.findall(r'https?://[^"\'\s<>\\)]+', body)))
    for u in urls:
        if HINT.search(u) and "w3.org" not in u:
            out("  url in page: %s" % u[:200])
    return scripts


def b_scripts(scripts):
    head("B", "Addresses mentioned inside Citizen Connect scripts")
    seen = set()
    for s in scripts[:12]:
        u = urllib.parse.urljoin(CC + "/", s)
        if re.search(r"jquery|bootstrap|google|cdn|gstatic|polyfill|fonts", u, re.I):
            continue
        st, body = get(u)
        out("  %s -> %s, %d bytes" % (u[:110], st, len(body) if isinstance(body, str) else 0))
        if st != 200 or not isinstance(body, str):
            continue
        for m in sorted(set(re.findall(r'https?://[^"\'\s<>\\)`]+', body))):
            if HINT.search(m) and m not in seen and "w3.org" not in m and "github" not in m:
                seen.add(m)
                out("    %s" % m[:200])


def c_probe():
    head("C", "Common data addresses on the site (read-only GETs)")
    for p in ("/api/311", "/api/requests", "/api/data", "/data", "/robots.txt", "/sitemap.xml", "/about"):
        st, body = get(CC + p)
        out("  %s -> %s %s" % (p, st, re.sub(r"\s+", " ", str(body)[:100]) if st == 200 else ""))
    for host in ("https://gis.littlerock.gov/arcgis/rest/services", "https://maps.littlerock.gov/arcgis/rest/services",
                 "https://maps.littlerock.gov/server/rest/services"):
        d, note = gj(host)
        if d is None:
            out("  %s -> %s" % (host, note))
            continue
        out("  %s folders=%s" % (host, d.get("folders")))
        for s in d.get("services", [])[:40]:
            out("    %s (%s)" % (s["name"], s["type"]))
        for f in d.get("folders", []):
            d2, n2 = gj(host + "/" + f)
            if d2:
                for s in d2.get("services", []):
                    out("    %s (%s)" % (s["name"], s["type"]))
            else:
                out("    folder %s -> %s" % (f, n2))


def main():
    out("Arkansas research check round 10. User-Agent: " + c.UA)
    try:
        sc = a_page()
        b_scripts(sc)
        c_probe()
    except Exception as e:
        out("  crashed: %r" % e)
    out("")
    out("Done. Paste this output back, or send backend\\arkansas_research_check10.log")
    with open(os.path.join(c.ROOT, "backend", "arkansas_research_check10.log"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(c._log))


if __name__ == "__main__":
    main()
