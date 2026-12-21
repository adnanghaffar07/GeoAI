"""Prints where the disk space goes: photo storage, the photo folders, AI model files, databases, logs.

    docker compose exec -T api python -m app.storage_report
Read-only. Sizes are as stored (photos are encrypted, which adds a few bytes per file)."""
from __future__ import annotations

import os
import re
import sys
from collections import defaultdict
from pathlib import Path

from sqlalchemy import text

from app.core.config import get_settings
from app.core.database import get_session_factory


def human(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:,.0f} {unit}" if unit == "B" else f"{n:,.2f} {unit}"
        n /= 1024
    return str(n)


def folder_size(path: Path) -> tuple[int, int]:
    total = files = 0
    if not path.exists():
        return 0, 0
    for root, _dirs, names in os.walk(path):
        for name in names:
            try:
                total += os.path.getsize(os.path.join(root, name))
                files += 1
            except OSError:
                pass
    return total, files


def line(label: str, size: int, files: int | None = None, note: str = "") -> None:
    count = f"{files:>9,} files" if files is not None else " " * 15
    print(f"  {label:<44}{human(size):>12}  {count}  {note}")


def main() -> int:
    root = get_settings().storage_dir
    print("=" * 78)
    print("1. PHOTO STORAGE (the app's own storage on this computer)")
    print("=" * 78)
    kinds: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    per_org: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    per_project: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])  # bytes, photos, previews
    pattern = re.compile(r"^org/([0-9a-f-]{36})/project/([0-9a-f-]{36})/(.+)$")
    for current, _dirs, names in os.walk(root):
        for name in names:
            full = os.path.join(current, name)
            try:
                size = os.path.getsize(full)
            except OSError:
                continue
            key = os.path.relpath(full, root).replace("\\", "/")
            match = pattern.match(key)
            if match:
                org, project, rest = match.groups()
                kind = "photo previews" if rest.endswith("/preview.jpg") else "photo originals" if "/original." in rest else "evidence photos / reports / other"
                per_org[org][0] += size
                per_org[org][1] += 1
                if kind != "evidence photos / reports / other":
                    per_project[project][0] += size
                    per_project[project][1 if kind == "photo originals" else 2] += 1
                    per_project[project][0] += 0
            else:
                kind = "temporary / keys / other"
            kinds[kind][0] += size
            kinds[kind][1] += 1
    total_bytes = sum(v[0] for v in kinds.values())
    total_files = sum(v[1] for v in kinds.values())
    for kind in ("photo originals", "photo previews", "evidence photos / reports / other", "temporary / keys / other"):
        line(kind, kinds[kind][0], kinds[kind][1])
    line("TOTAL photo storage", total_bytes, total_files)
    if kinds["photo originals"][1]:
        print(f"  average original: {human(kinds['photo originals'][0] / kinds['photo originals'][1])}, average preview: {human(kinds['photo previews'][0] / max(1, kinds['photo previews'][1]))}")

    names: dict[str, str] = {}
    org_names: dict[str, str] = {}
    db_rows: list[tuple[str, int]] = []
    tables: list[tuple[str, int, int]] = []
    try:
        with get_session_factory()() as db:
            for pid, name in db.execute(text("SELECT id::text, name FROM projects")):
                names[pid] = name
            for oid, name in db.execute(text("SELECT id::text, name FROM organizations")):
                org_names[oid] = name
            db_rows = [(n, s) for n, s in db.execute(text("SELECT datname, pg_database_size(datname) FROM pg_database WHERE NOT datistemplate ORDER BY 2 DESC"))]
            tables = [(n, s, r) for n, s, r in db.execute(text(
                "SELECT relname, pg_total_relation_size(c.oid), COALESCE(c.reltuples,0)::bigint FROM pg_class c "
                "JOIN pg_namespace n ON n.oid=c.relnamespace WHERE c.relkind='r' AND n.nspname='public' ORDER BY 2 DESC LIMIT 8"))]
    except Exception as error:  # the report still prints the folders
        print(f"  (database names not available: {type(error).__name__})")

    print("\n  By organization:")
    for org, (size, files) in sorted(per_org.items(), key=lambda kv: -kv[1][0]):
        line(org_names.get(org, org[:8]), size, files)
    print("\n  By project (photos and previews):")
    for project, (size, originals, previews) in sorted(per_project.items(), key=lambda kv: -kv[1][0]):
        line(names.get(project, project[:8])[:44], size, originals, f"{previews:,} previews")

    print("\n" + "=" * 78)
    print("2. PHOTO FOLDERS FOR THE SAMPLE DATA (on the host disk, inside the backend folder)")
    print("=" * 78)
    for label, path in (("sample-photos-rdd (the 10,000 photos)", "/app/sample-photos-rdd"), ("sample-photos (the original 46)", "/app/sample-photos")):
        size, files = folder_size(Path(path))
        line(label, size, files, "can be deleted once the fill is finished" if "rdd" in path else "")

    print("\n" + "=" * 78)
    print("3. AI MODEL FILES")
    print("=" * 78)
    size, files = folder_size(Path("/models"))
    line("/models (trained road-damage model, read only)", size, files)
    if Path("/models").exists():
        for child in sorted(Path("/models").iterdir()):
            s, f = folder_size(child) if child.is_dir() else (child.stat().st_size, 1)
            line("  " + child.name[:42], s, f)
    print("  The language model (Ollama) lives in its own Docker volume: see section 6.")

    print("\n" + "=" * 78)
    print("4. DATABASES (Docker volume db-data)")
    print("=" * 78)
    for name, size in db_rows:
        line(name, size)
    if tables:
        print("  Biggest tables in the main database:")
        for name, size, rows in tables:
            line("  " + name, size, None, f"about {rows:,} rows")

    print("\n" + "=" * 78)
    print("5. FORECASTING DATA AND LOGS")
    print("=" * 78)
    ml_total = 0
    for child in sorted(Path("/ml").iterdir()) if Path("/ml").exists() else []:
        if child.is_dir() and child.name not in {".git", "__pycache__"}:
            s, f = folder_size(child)
            ml_total += s
            if s > 5 * 1024 * 1024:
                line("ml/" + child.name, s, f)
    line("ml total (code, downloads, reports)", ml_total)
    logs = [p for p in Path("/app").glob("*.log")]
    line("backend log files", sum(p.stat().st_size for p in logs), len(logs))
    print()
    return 0


sys.exit(main())
