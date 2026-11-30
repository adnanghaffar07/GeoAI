"""Arkansas research check, round 9: Little Rock 311 dataset 2x6n-j9fb, live and archived sample.

Run: scripts\\arkansas-research-check9.bat. Log: backend\\arkansas_research_check9.log
Read-only. A 403/token answer is a block and is not worked around.
"""
import json
import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arkansas_research_check as c  # noqa: E402
from arkansas_research_check import get, gj, head, out  # noqa: E402

LIVE = "https://data.littlerock.gov/resource/2x6n-j9fb.json"
ARCH = "https://web.archive.org/web/20260221084701id_/https://data.littlerock.gov/resource/2x6n-j9fb.json"


def show(rows, label):
    out("  %s: %d rows" % (label, len(rows)))
    if not rows:
        return
    out("  fields: %s" % ", ".join(rows[0].keys()))
    for r in rows[:2]:
        out("  sample: %s" % {k: str(v)[:50] for k, v in r.items()})
    pot = [r for r in rows if re.search(r"pot ?hole|street repair|pavement", json.dumps(r), re.I)]
    out("  pothole-like rows in this sample: %d" % len(pot))
    for k in rows[0]:
        if re.search(r"date|created|opened", k, re.I):
            vals = sorted(str(r.get(k))[:10] for r in rows if r.get(k))
            if vals:
                out("  %s: %s to %s" % (k, vals[0], vals[-1]))
    for k in rows[0]:
        if re.search(r"type|categor|issue|descr|reason", k, re.I):
            cnt = {}
            for r in rows:
                cnt[r.get(k)] = cnt.get(r.get(k), 0) + 1
            out("  %s top: %s" % (k, sorted(cnt.items(), key=lambda kv: -kv[1])[:8]))


def a_live():
    head("A", "Live Socrata resource endpoint")
    d, note = gj(LIVE, {"$limit": "5", "f": None} if False else {"$limit": "5"})
    if d is None:
        out("  live -> %s" % note)
        st, body = get(LIVE, {"$limit": "5"})
        out("  raw: %s %s" % (st, str(body)[:200]))
        return False
    out("  live works. sample keys: %s" % (list(d[0].keys()) if d else d))
    st, body = get(LIVE, {"$select": "count(*)"})
    out("  count: %s %s" % (st, str(body)[:100]))
    return True


def b_archive():
    head("B", "Archived sample (2026-02-21), first 1000 rows")
    req = urllib.request.Request(ARCH, headers={"User-Agent": c.UA})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            raw = r.read()
        if raw[:2] == b"\x1f\x8b":
            import gzip
            raw = gzip.decompress(raw)
        body = raw.decode("utf-8", "replace")
    except Exception as e:
        out("  archive -> %r" % e)
        return
    try:
        rows = json.loads(body)
    except Exception:
        out("  not JSON: %r" % body[:200])
        return
    show(rows, "archived sample")
    d = os.path.join(c.ROOT, "backend", "research_downloads")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "littlerock_2x6n-j9fb_sample_20260221.json"), "w", encoding="utf-8") as fh:
        fh.write(body)


def main():
    out("Arkansas research check round 9. User-Agent: " + c.UA)
    for t in (a_live, b_archive):
        try:
            t()
        except Exception as e:
            out("  crashed: %r" % e)
    out("")
    out("Done. Paste this output back, or send backend\\arkansas_research_check9.log")
    with open(os.path.join(c.ROOT, "backend", "arkansas_research_check9.log"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(c._log))


if __name__ == "__main__":
    main()
