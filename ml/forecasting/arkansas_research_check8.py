"""Arkansas research check, round 8: find saved copies of Little Rock 311 dataset 2x6n-j9fb.

Run: scripts\\arkansas-research-check8.bat. Log: backend\\arkansas_research_check8.log
Lists archive captures of the raw 311 data; downloads the best one if it is a data file.
"""
import csv
import json
import os
import re
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arkansas_research_check as c  # noqa: E402
from arkansas_research_check import get, head, out  # noqa: E402

IDS = ["2x6n-j9fb", "f28w-j2qp", "qi3q-qqwp"]
POT = re.compile(r"pot ?hole|street repair|pavement|asphalt|street condition", re.I)
DATE = re.compile(r"date|created|opened|closed|time", re.I)


def cdx(pat, **kw):
    p = {"url": pat, "output": "json", "fl": "timestamp,original,length,statuscode,mimetype",
         "limit": "500"}
    p.update(kw)
    for _ in range(3):
        st, body = get("https://web.archive.org/cdx/search/cdx", p)
        if st == 200:
            try:
                return json.loads(body)[1:]
            except Exception:
                return []
        time.sleep(10)
    out("  CDX %s failed (%s)" % (pat, st))
    return []


def a_list():
    head("A", "Captures of the raw 311 dataset and its relatives")
    found = []
    for i in IDS:
        for pat in ("data.littlerock.gov/api/views/%s*" % i, "data.littlerock.gov/resource/%s*" % i,
                    "data.littlerock.gov/api/views/%s/*" % i, "data.littlerock.gov/api/geospatial/%s*" % i):
            rows = cdx(pat)
            out("  %s -> %d captures" % (pat, len(rows)))
            for r in rows[:25]:
                out("    %s %s len=%s status=%s %s" % tuple(r))
            found += [(i, r) for r in rows]
            time.sleep(5)
    return found


def b_download(found):
    head("B", "Download the largest saved data file for 2x6n-j9fb")
    cands = [r for i, r in found if i == "2x6n-j9fb" and r[3] == "200"
             and re.search(r"rows\.(csv|json)|resource/.*\.(csv|json)|\.csv|\.json", r[1])
             and int(r[2] or 0) > 100000]
    out("  candidates: %d" % len(cands))
    if not cands:
        out("  no saved data file for 2x6n-j9fb; only pages. Stop here.")
        return
    ts, url, length = max(cands, key=lambda r: int(r[2]))[:3]
    out("  using %s %s (%s bytes)" % (ts, url, length))
    dest_dir = os.path.join(c.ROOT, "backend", "research_downloads")
    os.makedirs(dest_dir, exist_ok=True)
    ext = "csv" if "csv" in url else "json"
    dest = os.path.join(dest_dir, "littlerock_2x6n-j9fb_%s.%s" % (ts, ext))
    req = urllib.request.Request("https://web.archive.org/web/%sid_/%s" % (ts, url), headers={"User-Agent": c.UA})
    try:
        with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as fh:
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                fh.write(b)
    except Exception as e:
        out("  download failed: %r" % e)
        return
    out("  saved %s (%d bytes)" % (dest, os.path.getsize(dest)))
    if ext != "csv":
        with open(dest, "r", encoding="utf-8", errors="replace") as fh:
            out("  first 600 chars: %r" % fh.read(600))
        return
    with open(dest, "r", encoding="utf-8", errors="replace", newline="") as fh:
        rd = csv.DictReader(fh)
        cols = rd.fieldnames or []
        out("  columns (%d): %s" % (len(cols), ", ".join(cols)))
        n = pot = geo = 0
        lo, hi, types = {}, {}, {}
        for row in rd:
            n += 1
            if POT.search(" ".join(str(v) for v in row.values())):
                pot += 1
            for k, v in row.items():
                if DATE.search(k or "") and v:
                    m = re.match(r"(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})", v)
                    if m:
                        d = m.group(1)
                        if "/" in d:
                            d = "%s-%s-%s" % (d[6:], d[:2], d[3:5])
                        lo[k] = min(lo.get(k, d), d)
                        hi[k] = max(hi.get(k, d), d)
                if re.search(r"type|categor|issue|request|descr", k or "", re.I):
                    t = types.setdefault(k, {})
                    if len(t) < 3000:
                        t[v] = t.get(v, 0) + 1
            if any(re.search(r"lat", k or "", re.I) and v for k, v in row.items()):
                geo += 1
        out("  rows: %d; pothole-like rows: %d; rows with a latitude: %d" % (n, pot, geo))
        for k in lo:
            out("  date column %s: %s to %s" % (k, lo[k], hi[k]))
        for k, t in types.items():
            out("  %s: %d distinct; top: %s" % (k, len(t), sorted(t.items(), key=lambda kv: -kv[1])[:10]))
        pm = {}
        for k, t in types.items():
            for v, cnt in t.items():
                if v and POT.search(v):
                    pm[(k, v)] = cnt
        out("  pothole-type values: %s" % pm)


def main():
    out("Arkansas research check round 8. User-Agent: " + c.UA)
    try:
        found = a_list()
        b_download(found)
    except Exception as e:
        out("  crashed: %r" % e)
    out("")
    out("Done. Paste this output back, or send backend\\arkansas_research_check8.log")
    with open(os.path.join(c.ROOT, "backend", "arkansas_research_check8.log"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(c._log))


if __name__ == "__main__":
    main()
