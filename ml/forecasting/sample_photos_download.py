"""Download freely licensed road photos from Wikimedia Commons into backend\\sample-photos (for the sample data).

Run: scripts\\download-sample-photos.bat. Every photo's author, licence and page address are written to
backend\\sample-photos\\CREDITS.txt: keep it with the photos, most of these licences need the author named.
Safe to run again: photos already downloaded are skipped. Log: backend\\sample-photos-download.log
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "backend", "sample-photos")
LOG = os.path.join(ROOT, "backend", "sample-photos-download.log")
API = "https://commons.wikimedia.org/w/api.php"
AGENT = "GeoInfraLens-sample-data/0.1 (road survey demo; contact: project owner)"
# Commons categories to look in (a category that does not exist is skipped). Subcategories are read one level down.
CATEGORIES = ["Potholes", "Cracks in roads", "Asphalt roads", "Road surface damage", "Alligator cracking", "Pavement cracks", "Roads in California"]
PER_CATEGORY = 20
MAX_TOTAL = 70
lines = []


def out(message=""):
    print(message, flush=True)
    lines.append(str(message))


# Titles that are not road damage (natural rock "potholes", river banks, panoramas): never kept
EXCLUDE = re.compile(r"bourke|panorama|piedras|river|arakawa|rock|stone|cave|waterfall|landform|karst|glacial|jonction|mont_n|montón", re.I)


def fetch(url, timeout):
    """Open an address; when the service says "too many requests" (429) wait as long as it asks and try again."""
    for attempt in range(6):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code not in (429, 503) or attempt == 5:
                raise
            wait = min(int(error.headers.get("Retry-After") or 0) or 10 * (attempt + 1), 90)
            out("    (the service asked us to slow down: waiting %d s)" % wait)
            time.sleep(wait)


def api(params):
    url = API + "?" + urllib.parse.urlencode({**params, "format": "json", "formatversion": "2"})
    return json.loads(fetch(url, 60).decode("utf-8"))


def members(category, kind):
    data = api({"action": "query", "list": "categorymembers", "cmtitle": "Category:" + category, "cmtype": kind, "cmlimit": "100"})
    return [m["title"] for m in data.get("query", {}).get("categorymembers", [])]


def file_titles(category):
    titles = members(category, "file")
    for sub in members(category, "subcat")[:6]:
        titles += members(sub.replace("Category:", ""), "file")
    return [t for t in titles if t.lower().endswith((".jpg", ".jpeg", ".png")) and not EXCLUDE.search(t)][:PER_CATEGORY * 2]


def info(title):
    data = api({"action": "query", "titles": title, "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": "1280"})
    pages = data.get("query", {}).get("pages", [])
    return (pages[0].get("imageinfo") or [None])[0] if pages else None


def clean(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", text or "")).strip()


def main():
    os.makedirs(OUT, exist_ok=True)
    credits_path = os.path.join(OUT, "CREDITS.txt")
    done = set()
    if os.path.exists(credits_path):
        done = set(re.findall(r"^FILE: (.+)$", open(credits_path, encoding="utf-8").read(), re.M))
    for name in list(os.listdir(OUT)):  # photos kept by an earlier run that are not road damage (rock formations, river banks)
        if EXCLUDE.search(name) and name.lower().endswith((".jpg", ".jpeg", ".png")):
            os.remove(os.path.join(OUT, name))
            out("Removed %s (not road damage)" % name)
    saved = len([f for f in os.listdir(OUT) if f.lower().endswith((".jpg", ".jpeg", ".png"))])
    out("Photos already in the folder: %d" % saved)
    for category in CATEGORIES:
        if saved >= MAX_TOTAL:
            break
        try:
            titles = file_titles(category)
        except Exception as error:  # a category that cannot be read is skipped, the rest go on
            out("  %s: could not be read (%r)" % (category, error))
            continue
        out("Category %s: %d candidate photos" % (category, len(titles)))
        taken = 0
        for title in titles:
            if taken >= PER_CATEGORY or saved >= MAX_TOTAL:
                break
            name = re.sub(r"[^A-Za-z0-9._-]+", "_", title.replace("File:", ""))[:90]
            if name in done or os.path.exists(os.path.join(OUT, name)):
                continue
            try:
                meta = info(title)
                if not meta or meta.get("thumbwidth", 0) < 600:
                    continue
                body = fetch(meta.get("thumburl") or meta["url"], 90)
                with open(os.path.join(OUT, name), "wb") as handle:
                    handle.write(body)
                ext = meta.get("extmetadata", {})
                with open(credits_path, "a", encoding="utf-8") as handle:
                    handle.write("FILE: %s\n  Author: %s\n  Licence: %s\n  Page: %s\n\n" % (
                        name, clean(ext.get("Artist", {}).get("value")) or "see page", clean(ext.get("LicenseShortName", {}).get("value")) or "see page", meta.get("descriptionurl", "")))
                taken += 1
                saved += 1
                out("  saved %s" % name)
            except Exception as error:
                out("  skipped %s (%r)" % (title, error))
            time.sleep(2.5)  # be polite to the service (it limits fast downloads)
    out("")
    out("Done. %d photos in backend\\sample-photos (credits in CREDITS.txt)." % saved)
    if saved == 0:
        out("No photos were downloaded. Check the internet connection and send me backend\\sample-photos-download.log")
    with open(LOG, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))
    return 0 if saved else 1


if __name__ == "__main__":
    sys.exit(main())
