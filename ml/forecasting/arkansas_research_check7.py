"""Arkansas research check, round 7: read dataset names from archived page addresses.

Run: scripts\\arkansas-research-check7.bat. Log: backend\\arkansas_research_check7.log
Few requests, slow on purpose (the archive refused rapid calls in round 6).
"""
import json
import os
import re
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arkansas_research_check as c  # noqa: E402
from arkansas_research_check import get, head, out  # noqa: E402

KEY = re.compile(r"311|request|service|work|street|pothole|pavement|repair|public-works|citizen|complaint", re.I)


def cdx(pat, **kw):
    p = {"url": pat, "output": "json", "fl": "timestamp,original", "collapse": "urlkey", "limit": "5000"}
    p.update(kw)
    for attempt in range(3):
        st, body = get("https://web.archive.org/cdx/search/cdx", p)
        if st == 200:
            try:
                return json.loads(body)[1:]
            except Exception:
                return []
        time.sleep(10)
    out("  CDX %s failed (%s)" % (pat, st))
    return []


def a_slugs():
    head("A", "Dataset names from archived page addresses")
    allrows = {}
    for pat in ("data.littlerock.gov/Basic-City-Services/*", "data.littlerock.gov/*/*/*"):
        rows = cdx(pat, limit="10000")
        out("  CDX %s -> %d captures" % (pat, len(rows)))
        for ts, u in rows:
            if re.search(r"/[a-z0-9]{4}-[a-z0-9]{4}(/|$|\?)", u) and "/api/" not in u and "/resource/" not in u:
                key = re.sub(r"[?#].*", "", re.sub(r"/data$", "", u.split("://")[-1]))
                allrows.setdefault("https://" + key, ts)
        time.sleep(5)
    out("  dataset pages archived: %d" % len(allrows))
    hits = []
    for u in sorted(allrows):
        slug = u.split("data.littlerock.gov/")[-1]
        flag = "  <== " if KEY.search(slug) else "     "
        out("%s%s %s" % (flag, allrows[u], slug))
        if KEY.search(slug):
            hits.append(u)
    out("  keyword hits: %d" % len(hits))
    return allrows


def b_pages(allrows):
    head("B", "Read the archived 311 summary pages for their source dataset")
    for u, ts in sorted(allrows.items()):
        if not re.search(r"311", u):
            continue
        req = urllib.request.Request("https://web.archive.org/web/%sid_/%s" % (ts, u), headers={"User-Agent": c.UA})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                html = r.read().decode("utf-8", "replace")
        except Exception as e:
            out("  %s -> %s" % (u, str(e)[:60]))
            time.sleep(8)
            continue
        out("  %s (%d bytes)" % (u, len(html)))
        for m in sorted(set(re.findall(r'"(?:parentUid|viewType|name|tableId|description)"\s*:\s*"([^"]{3,160})"', html)))[:12]:
            out("    meta: %s" % m)
        for m in sorted(set(re.findall(r"[a-z0-9]{4}-[a-z0-9]{4}", html)))[:15]:
            out("    id seen: %s" % m)
        time.sleep(8)


def main():
    out("Arkansas research check round 7. User-Agent: " + c.UA)
    try:
        rows = a_slugs()
        b_pages(rows)
    except Exception as e:
        out("  crashed: %r" % e)
    out("")
    out("Done. Paste this output back, or send backend\\arkansas_research_check7.log")
    with open(os.path.join(c.ROOT, "backend", "arkansas_research_check7.log"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(c._log))


if __name__ == "__main__":
    main()
