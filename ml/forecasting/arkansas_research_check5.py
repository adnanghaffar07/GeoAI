"""Arkansas research check, round 5: open the archived Little Rock file piyt-g5xb.

Run: scripts\\arkansas-research-check5.bat. Log: backend\\arkansas_research_check5.log
Downloads one public archived CSV (about 29 MB) into backend\\research_downloads\\ for inspection.
"""
import csv
import io
import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arkansas_research_check as c  # noqa: E402
from arkansas_research_check import get, head, out  # noqa: E402

WB = "https://web.archive.org/web/%sid_/%s"
CSV_TS = "20250515230236"
CSV_URL = "https://data.littlerock.gov/api/views/piyt-g5xb/rows.csv"
PEEKS = [("20260225143106", "bz82-34ep"), ("20260302044434", "vthq-dt7e"), ("20260222014155", "rbm6-f57u"),
         ("20260301025038", "ysqk-d7nm"), ("20260311124023", "nhui-4b9r"), ("20260221161626", "8hqm-fixb")]
DATE = re.compile(r"date|created|opened|closed|time", re.I)
POT = re.compile(r"pot ?hole|street repair|pavement|asphalt", re.I)


def a_download():
    head("A", "Download and inspect piyt-g5xb rows.csv")
    dest_dir = os.path.join(c.ROOT, "backend", "research_downloads")
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, "littlerock_piyt-g5xb_%s.csv" % CSV_TS)
    if not os.path.exists(dest) or os.path.getsize(dest) < 1000000:
        req = urllib.request.Request(WB % (CSV_TS, CSV_URL), headers={"User-Agent": c.UA})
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
    with open(dest, "r", encoding="utf-8", errors="replace", newline="") as fh:
        rd = csv.DictReader(fh)
        cols = rd.fieldnames or []
        out("  columns (%d): %s" % (len(cols), ", ".join(cols)))
        n = 0
        mins, maxs, pot, samples = {}, {}, 0, []
        types = {}
        for row in rd:
            n += 1
            txt = " ".join(str(v) for v in row.values())
            if POT.search(txt):
                pot += 1
            for k, v in row.items():
                if DATE.search(k or "") and v:
                    m = re.match(r"(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})", v)
                    if m:
                        d = m.group(1)
                        if "/" in d:
                            d = "%s-%s-%s" % (d[6:], d[:2], d[3:5])
                        mins[k] = min(mins.get(k, d), d)
                        maxs[k] = max(maxs.get(k, d), d)
            for k in cols:
                if re.search(r"type|category|issue|request|service|description", k, re.I):
                    types.setdefault(k, {})
                    if len(types[k]) < 3000:
                        types[k][row.get(k)] = types[k].get(row.get(k), 0) + 1
            if n <= 3:
                samples.append(row)
        out("  rows: %d; rows mentioning pothole/street repair/pavement: %d" % (n, pot))
        for k in mins:
            out("  date column %s: %s to %s" % (k, mins[k], maxs[k]))
        for k, v in types.items():
            top = sorted(v.items(), key=lambda kv: -kv[1])[:8]
            out("  %s: %d distinct; top: %s" % (k, len(v), top))
        for s in samples:
            out("  sample row: %s" % {k: (v or "")[:60] for k, v in list(s.items())[:25]})


def b_peeks():
    head("B", "Peek at the other big archived files (first 400 bytes)")
    for ts, i in PEEKS:
        url = "https://data.littlerock.gov/api/views/%s/rows.json" % i
        req = urllib.request.Request(WB % (ts, url), headers={"User-Agent": c.UA, "Range": "bytes=0-1500"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read(1500).decode("utf-8", "replace")
        except Exception as e:
            out("  %s -> %r" % (i, e))
            continue
        names = re.findall(r'"name"\s*:\s*"([^"]+)"', body)
        out("  %s first bytes: %r" % (i, re.sub(r"\s+", " ", body[:300])))


def main():
    out("Arkansas research check round 5. User-Agent: " + c.UA)
    for t in (a_download, b_peeks):
        try:
            t()
        except Exception as e:
            out("  test crashed: %r (continuing)" % e)
    out("")
    out("Done. Paste this output back, or send backend\\arkansas_research_check5.log")
    try:
        log = os.path.join(c.ROOT, "backend", "arkansas_research_check5.log")
        with open(log, "w", encoding="utf-8") as fh:
            fh.write("\n".join(c._log))
    except Exception as e:
        print("could not write log: %r" % e)


if __name__ == "__main__":
    main()
