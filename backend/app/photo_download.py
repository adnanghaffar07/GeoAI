"""Downloads free road photos and keeps a chosen number of them in one folder.

    docker compose exec api python -m app.photo_download --total 10000

Tries the sources in this order until the total is reached (a source that refuses is skipped and said so):
  1. RDD2022 country zips (United States, Czech, Japan; CC BY-SA 4.0), from the dataset's own bucket
  2. RDD2022 on figshare (the same data, listed through figshare's public API)
  3. Road Surface Irregularities, Zenodo (CC BY 4.0, one 13 GB zip; mostly Lithuania and South Africa)
Zip files are kept in <out>/_zips while working and deleted afterwards (--keep-zips keeps them). Credits go to <out>/CREDITS.txt.
Use --source rdd|figshare|zenodo to try only one. Nothing is sent anywhere.
"""
from __future__ import annotations

import argparse
import random
import shutil
import time as _time
import sys
import zipfile
from pathlib import Path

import requests

RDD_BASE = "https://bigdatacup.s3.ap-northeast-1.amazonaws.com/2022/CRDDC2022/RDD2022/Country_Specific_Data_CRDDC2022/"
FIGSHARE_API = "https://api.figshare.com/v2/articles/21431547"
ZENODO_ZIP = "https://zenodo.org/records/18789662/files/Road-surface-irregularities-dataset.zip?download=1"
PHOTO_TYPES = (".jpg", ".jpeg", ".png")
COUNTRIES = ("United_States", "Czech", "Japan")
CREDITS = {
    "rdd": "Road photos: RDD2022 - The multi-national Road Damage Dataset released through CRDDC'2022.\n"
    "Authors: Deeksha Arya, Hiroya Maeda, Yoshihide Sekimoto and others. Article: https://doi.org/10.1002/gdj3.260\n"
    "Source: https://github.com/sekilab/RoadDamageDetector  Licence of the images: CC BY-SA 4.0\n",
    "zenodo": "Road photos: Road Surface Irregularities Dataset, Sabanovic, Eldar (Vilnius Gediminas Technical University), Zenodo.\n"
    "https://zenodo.org/records/18789662  Licence: CC BY 4.0. A subset comes from the South African pothole dataset of S. Nienaber et al. (2015).\n",
}


class Blocked(Exception):
    pass


def _download(url: str, target: Path) -> None:
    """Download with resume: a broken connection (common on 13 GB files) continues from the bytes already saved."""
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        return
    partial = target.with_suffix(".part")
    mark = 0
    for attempt in range(1, 31):
        have = partial.stat().st_size if partial.exists() else 0
        headers = {"Range": f"bytes={have}-"} if have else {}
        try:
            with requests.get(url, stream=True, timeout=60, headers=headers) as answer:
                if answer.status_code == 416:  # everything was already saved
                    break
                if answer.status_code not in (200, 206):
                    raise Blocked(f"HTTP {answer.status_code}")
                if answer.status_code == 200 and have:  # the server ignored the range: start again
                    have = 0
                total = have + int(answer.headers.get("content-length") or 0)
                with partial.open("ab" if have else "wb") as handle:
                    for chunk in answer.iter_content(1024 * 1024):
                        handle.write(chunk)
                        have += len(chunk)
                        if have - mark >= 500 * 1024 * 1024:
                            mark = have
                            print(f"  {target.name}: {have // (1024 * 1024)} MB of {total // (1024 * 1024)} MB", flush=True)
                break
        except requests.RequestException as error:
            if attempt == 30:
                raise Blocked(f"connection kept breaking ({type(error).__name__})") from error
            print(f"  connection broke at {have // (1024 * 1024)} MB; continuing (try {attempt + 1})", flush=True)
            _time.sleep(5)
    partial.replace(target)


def _images(archive: zipfile.ZipFile, need_images_folder: bool) -> list[str]:
    names = [n for n in archive.namelist() if n.lower().endswith(PHOTO_TYPES) and not n.startswith("__MACOSX")]
    if need_images_folder:
        names = [n for n in names if "/images/" in n.replace("\\", "/")]
    return sorted(names)


def _take(archive_path: Path, tag: str, out: Path, want: int, everything: bool, need_images_folder: bool) -> int:
    rng = random.Random(2022)
    with zipfile.ZipFile(archive_path) as archive:
        names = _images(archive, need_images_folder)
        by_country = {c: [n for n in names if f"/{c.lower()}/" in n.lower().replace("\\", "/")] for c in COUNTRIES}
        if everything and any(by_country.values()):  # one zip with every country: United States, Czech, then Japan for the rest
            chosen = []
            for country in COUNTRIES:
                group, room = by_country[country], want - len(chosen)
                chosen += group if len(group) <= room else rng.sample(group, room)
            chosen = sorted(chosen)
            print("  " + ", ".join(f"{c}: {len(g)}" for c, g in by_country.items()) + " photos found", flush=True)
        else:
            chosen = names if everything and len(names) <= want else sorted(rng.sample(names, min(want, len(names))))
        for i, name in enumerate(chosen):
            target = out / f"{tag}-{i:05d}{Path(name).suffix.lower()}"
            if not target.exists():
                with archive.open(name) as src, target.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
    print(f"  {tag}: {len(names)} photos in the zip, {len(chosen)} kept", flush=True)
    return len(chosen)


def _figshare_files() -> list[tuple[str, str]]:
    answer = requests.get(FIGSHARE_API, timeout=60)
    if answer.status_code != 200:
        raise Blocked(f"HTTP {answer.status_code}")
    files = [(f["name"], f["download_url"]) for f in answer.json().get("files", []) if f["name"].lower().endswith(".zip")]
    print("  figshare lists: " + ", ".join(n for n, _ in files), flush=True)
    wanted = [(n, u) for c in COUNTRIES for n, u in files if c.lower() in n.lower()]
    return wanted or files[:1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--total", type=int, default=10000)
    ap.add_argument("--out", type=Path, default=Path("/app/sample-photos-rdd"))
    ap.add_argument("--source", choices=["auto", "rdd", "figshare", "zenodo"], default="auto")
    ap.add_argument("--keep-zips", action="store_true")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    zips = a.out / "_zips"
    kept = len([p for p in a.out.iterdir() if p.suffix.lower() in PHOTO_TYPES])
    if kept:
        print(f"{kept} photos are already in {a.out}.")
    used: set[str] = set()

    def run(group: str, items: list[tuple[str, str, str]], need_images_folder: bool, everything_first: bool) -> None:
        nonlocal kept
        for tag, url, filename in items:
            if kept >= a.total:
                return
            target = zips / filename
            print(f"[{group}] {tag}: downloading ...", flush=True)
            try:
                _download(url, target)
            except Blocked as error:
                print(f"  refused or not reachable: {error}", flush=True)
                continue
            kept += _take(target, f"{group}-{tag}", a.out, a.total - kept, everything_first, need_images_folder)
            used.add("zenodo" if group == "zenodo" else "rdd")
            if not a.keep_zips:
                target.unlink(missing_ok=True)

    order = ["rdd", "figshare", "zenodo"] if a.source == "auto" else [a.source]
    for group in order:
        if kept >= a.total:
            break
        if group == "rdd":
            run("rdd", [(c, RDD_BASE + f"RDD2022_{c}.zip", f"RDD2022_{c}.zip") for c in COUNTRIES], True, True)
        elif group == "figshare":
            try:
                found = _figshare_files()
            except (Blocked, requests.RequestException, ValueError) as error:
                print(f"[figshare] not usable: {error}", flush=True)
                continue
            run("figshare", [(Path(n).stem, u, n) for n, u in found], True, True)
        else:
            print("[zenodo] this is one 13 GB zip; it can take an hour or more.", flush=True)
            run("zenodo", [("roads", ZENODO_ZIP, "Road-surface-irregularities-dataset.zip")], False, False)
    if used:
        (a.out / "CREDITS.txt").write_text("\n".join(CREDITS[k] for k in sorted(used)), encoding="utf-8")
    print(f"Done. {kept} photos in {a.out}." + (" Credits written to CREDITS.txt." if used else ""))
    if kept < a.total:
        print(f"Only {kept} of {a.total} photos could be downloaded. Send me this output.")
    return 0 if kept else 1


sys.exit(main())
