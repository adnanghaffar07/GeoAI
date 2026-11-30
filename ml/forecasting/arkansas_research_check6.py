"""Arkansas research check, round 6: name every archived Little Rock dataset.

Run: scripts\\arkansas-research-check6.bat. Log: backend\\arkansas_research_check6.log
Reads only archived dataset metadata (small JSON), no big downloads.
"""
import json
import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arkansas_research_check as c  # noqa: E402
from arkansas_research_check import get, head, out  # noqa: E402

KEY = re.compile(r"311|request|service|work.?order|street|pothole|pavement|repair|public works|citizen|complaint|code", re.I)


def a_names():
    head("A", "Titles of archived Little Rock datasets")
    ids = {}
    for pat in ("data.littlerock.gov/api/views/*", "data.littlerock.gov/resource/*", "data.littlerock.gov/*/*/????-????"):
        st, body = get("https://web.archive.org/cdx/search/cdx", {
            "url": pat, "output": "json", "fl": "timestamp,original", "collapse": "urlkey", "limit": "3000"})
        try:
            rows = json.loads(body)[1:]
        except Exception:
            rows = []
        out("  CDX %s -> %d captures" % (pat, len(rows)))
        for ts, u in rows:
            m = re.search(r"/([a-z0-9]{4}-[a-z0-9]{4})", u)
            if m:
                ids.setdefault(m.group(1), (ts, u))
    out("  distinct dataset ids: %d" % len(ids))
    hits = []
    for i in sorted(ids):
        url = "https://data.littlerock.gov/api/views/%s.json" % i
        req = urllib.request.Request("https://web.archive.org/web/2id_/" + url, headers={"User-Agent": c.UA})
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                d = json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:
            title = None
            out("  %s -> no archived metadata (%s)" % (i, str(e)[:40]))
            continue
        title = d.get("name")
        cols = [x.get("name") for x in d.get("columns", [])][:12]
        line = "  %s | %s | rows updated %s | cols: %s" % (i, title, d.get("rowsUpdatedAt"), cols)
        out(line)
        if KEY.search(title or ""):
            hits.append(i)
    out("")
    out("  names matching request/311/street/etc: %s" % hits)


def main():
    out("Arkansas research check round 6. User-Agent: " + c.UA)
    try:
        a_names()
    except Exception as e:
        out("  test crashed: %r" % e)
    out("")
    out("Done. Paste this output back, or send backend\\arkansas_research_check6.log")
    with open(os.path.join(c.ROOT, "backend", "arkansas_research_check6.log"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(c._log))


if __name__ == "__main__":
    main()
