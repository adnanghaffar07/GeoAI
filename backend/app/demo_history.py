"""Fill the sample organization with a month of daily history, so the dashboard charts are full.

Run `python -m app.demo_data` first (it creates the demo organization), then:

    docker compose exec api python -m app.demo_history            # the last 30 days
    docker compose exec api python -m app.demo_history --since 2026-11-01  # from a given day

Every day gets photos from the field collector, AI suggestions, and reviews by the reviewer (verified, rejected, needs a
field check), plus inspections that move from planned to resolved over the following days. It goes through the same service
code as the app; only the clock is set to each day while that day's records are created, so the Activity chart,
Review progress and the lists show real-looking dates.

Safe to run again: days that already have history are skipped, so running it each day (or before a demo) only adds the days
since the last run. Everything is made up and sample data; the other organizations are never touched.
"""

import argparse
import io
import random
import sys
import time as _time
import uuid
from pathlib import Path
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from PIL import Image as PILImage
from PIL import ImageEnhance
from sqlalchemy import event, select
from sqlalchemy.orm import Session

from app import demo_data
from app.cli import CommandError
from app.core.auth import load_project_context
from app.core.database import get_session_factory
from app.demo_data import EMAIL_DOMAIN, PARTNER_PREFIX, TYPES, Area, _dms, road_photo
from app.models import Finding, Image, Organization, Project, User
from app.models.base import Base
from app.schemas.findings import ReviewRequest
from app.schemas.images import LatLon
from app.schemas.priority import InspectionPlan, InspectionUpdate
from app.services import analysis, findings, images, inspections
from app.services.dashboard import WAITING
from app.storage import StorageUnavailableError
from app.storage import exists as _file_exists

FIELD_PREFIX = "field-survey-"  # file names of the extra photos added by add_photo_batch
PREFIX = "daily-survey-"  # file names of the daily photos (the first sample photos are called survey-street-...)
STAMPED = ("created_at", "queued_at", "added_at", "computed_at", "updated_at")
SEVERITIES = ["low", "medium", "high"]


class FakeClock:
    """The time the app's own code sees while a demo day is built (all stored times are UTC)."""

    def __init__(self) -> None:
        self.now = datetime.now(UTC)
        self._saved: list[tuple[Any, Any]] = []

    def set(self, day: date, hour: int, minute: int = 0) -> None:
        moment = datetime.combine(day, time(hour, minute), tzinfo=UTC)
        self.now = min(moment, datetime.now(UTC))  # never in the future

    def _stamp(self, _mapper: Any, _connection: Any, target: Any) -> None:
        for name in STAMPED:
            if hasattr(target, name) and getattr(target, name) is None:
                setattr(target, name, self.now)

    def __enter__(self) -> "FakeClock":
        from app.models import base

        original = base.utc_now
        for name, module in list(sys.modules.items()):
            if name.startswith("app.") and getattr(module, "utc_now", None) is original:
                self._saved.append((module, original))
                module.utc_now = lambda: self.now
        event.listen(Base, "before_insert", self._stamp, propagate=True)
        return self

    def __exit__(self, *_exc: object) -> None:
        for module, original in self._saved:
            module.utc_now = original
        event.remove(Base, "before_insert", self._stamp)


PHOTO_TYPES = {".jpg", ".jpeg", ".png"}


def photo_files(folder: Path | None) -> list[Path]:
    """The photos a person put in a folder (jpg / png), in a fixed order; empty when no folder is given."""
    if folder is None:
        return []
    if not folder.is_dir():
        raise CommandError(f"The photo folder {folder} does not exist.")
    files = sorted(p for p in folder.iterdir() if p.suffix.lower() in PHOTO_TYPES)
    if not files:
        raise CommandError(f"No .jpg or .png photos found in {folder}.")
    return files


def real_photo(path: Path, seed: int, gps: tuple[float, float] | None, day: date) -> bytes:
    """A supplied road photo, changed a little each time it is used (crop, brightness, size) so every upload is a different
    file, with the survey position and the capture day written into it like a camera would."""
    rng = random.Random(seed)
    with PILImage.open(path) as source:
        photo = source.convert("RGB")
    width, height = photo.size
    keep = rng.uniform(0.85, 1.0)
    left, top = rng.randint(0, int(width * (1 - keep))), rng.randint(0, int(height * (1 - keep)))
    photo = photo.crop((left, top, left + int(width * keep), top + int(height * keep)))
    photo.thumbnail((1600, 1600))
    photo = ImageEnhance.Brightness(photo).enhance(rng.uniform(0.9, 1.1))
    exif = PILImage.Exif()
    exif[0x010F] = "Survey camera"
    if gps is not None:
        latitude, longitude = gps
        exif.get_ifd(0x8825).update({1: "N" if latitude >= 0 else "S", 2: _dms(latitude), 3: "E" if longitude >= 0 else "W", 4: _dms(longitude)})
    exif.get_ifd(0x8769)[0x9003] = f"{day:%Y:%m:%d} {rng.randint(8, 11):02d}:{rng.randint(0, 59):02d}:00"
    exif.get_ifd(0x8769)[0x9011] = "-07:00"
    buffer = io.BytesIO()
    photo.save(buffer, format="JPEG", quality=88, exif=exif)
    return buffer.getvalue()


def _people(db: Session) -> dict[str, list[User]]:
    """The sample teammates by role: several managers, reviewers and collectors, who share the daily work."""
    out: dict[str, list[User]] = {"manager": [], "reviewer": [], "collector": []}
    for key in demo_data.PEOPLE:
        group = next((g for g in out if key.startswith(g)), None)
        if group is None:
            continue
        user = db.scalar(select(User).where(User.email == f"{key}@{EMAIL_DOMAIN}"))
        if user is None:
            raise CommandError(f"Sample user {key}@{EMAIL_DOMAIN} not found. Run `python -m app.demo_data` first.")
        out[group].append(user)
    return out


def _days_done(db: Session, project_id: uuid.UUID) -> set[date]:
    names = db.scalars(select(Image.original_filename).where(Image.project_id == project_id, Image.original_filename.like(PREFIX + "%")))
    return {date.fromisoformat(n[len(PREFIX) : len(PREFIX) + 10]) for n in names}


def _photo_count(day: date, rng: random.Random, progress: float) -> int:
    """Busy weekdays, quiet weekends, and a slow build-up towards today."""
    if day.weekday() >= 5:
        return rng.randint(1, 3)
    return max(1, round(rng.randint(4, 8) + 3 * progress))


def _upload_with_retries(db: Session, collector: Any, data: bytes, filename: str) -> Any:
    """Store one photo. The organization's own storage can answer with a short-lived error (for example HTTP 500), so a failed
    attempt is repeated a few times with a growing pause before the run gives up."""
    for attempt in range(1, 6):
        try:
            return images.upload_image(db, collector, upload=io.BytesIO(data), filename=filename, device_location=None)
        except StorageUnavailableError as error:
            db.rollback()
            if attempt == 5:
                raise
            print(f"    storage problem ({error}); trying again in {5 * attempt} s", flush=True)
            _time.sleep(5 * attempt)


def _review_day(db: Session, clock: FakeClock, people: dict[str, list[User]], project: Project, day: date, today: date, rng: random.Random, manager: Any, reviewers: list[Any], stats: dict[str, int]) -> dict[str, int]:
    """The rest of a sample day: reviewers work through the AI suggestions, the manager plans inspections."""
    # afternoon: the reviewer works through the suggestions (the newest days are left waiting more often)
    leave_waiting = 0.05 + 0.5 * max(0.0, 1 - (today - day).days / 4)
    todo = list(db.scalars(select(Finding).where(Finding.project_id == project.id, Finding.origin == "ai", Finding.review_status.in_(WAITING)).order_by(Finding.created_at)))
    verified: list[Finding] = []
    for k, finding in enumerate(todo):
        if rng.random() < leave_waiting:
            continue
        clock.set(day, 13 + k % 5, rng.randint(0, 59))
        choice = rng.choices(["verify", "reject", "needs_field_check"], [0.65, 0.2, 0.15])[0]
        body: dict[str, Any] = {"action": choice, "version": finding.version}
        if choice == "verify":
            body["type_key"] = finding.predicted_type_key or rng.choice(TYPES)
            body["severity_key"] = rng.choices(SEVERITIES, [0.4, 0.4, 0.2])[0]
        elif choice == "reject":
            body["reason"] = rng.choice(["Shadow, not damage.", "Old patch, already repaired.", "Not a road surface."])
        else:
            body["reason"] = "Too far away to judge."
        done = findings.review(db, rng.choice(reviewers), finding.id, ReviewRequest(**body))
        if choice == "verify":
            stats["verified"] += 1
            verified.append(done)
        elif choice == "reject":
            stats["rejected"] += 1
        else:
            stats["field_check"] += 1

    # late afternoon: the manager plans inspections for some verified findings
    clock.set(day, 16, rng.randint(0, 40))
    for finding in verified:
        if rng.random() < 0.4:
            inspections.plan(db, manager, finding, InspectionPlan(owner_user_id=rng.choice(people["collector"]).id, planned_date=day + timedelta(days=rng.randint(1, 4))))
            stats["inspections"] += 1
    return stats



def _fill_day(db: Session, clock: FakeClock, people: dict[str, list[User]], project: Project, number: int, area: Area, day: date, progress: float, today: date, files: list[Path]) -> dict[str, int]:
    rng = random.Random(f"{project.id}-{day}")
    collectors = [load_project_context(db, u, project.id) for u in people["collector"]]
    manager = load_project_context(db, rng.choice(people["manager"]), project.id)
    reviewers = [load_project_context(db, u, project.id) for u in people["reviewer"]]
    stats = {"photos": 0, "verified": 0, "rejected": 0, "field_check": 0, "inspections": 0}

    # morning: the collector uploads photos
    for k in range(_photo_count(day, rng, progress)):
        clock.set(day, 8 + k % 4, rng.randint(0, 59))
        gps = area.point(rng) if rng.random() < 0.85 else None
        kind = rng.choices(["normal", "blurry", "dark"], [0.85, 0.08, 0.07])[0]
        seed = number * 1_000_000 + day.toordinal() * 40 + k
        if files:
            kind = "normal"
            data = real_photo(files[rng.randrange(len(files))], seed, gps, day)
        else:
            data = road_photo(seed, gps=gps, kind=kind)
        collector = rng.choice(collectors)  # a different field collector each time
        outcome = _upload_with_retries(db, collector, data, f"{PREFIX}{day}-{number}-{k + 1}.jpg")
        stats["photos"] += 1
        if gps is None and kind == "normal":
            lat, lon = area.point(rng)
            images.set_location(db, collector, outcome.image, LatLon(latitude=lat, longitude=lon))
            db.commit()

    # late morning: the AI looks at the new photos
    clock.set(day, 11, rng.randint(0, 40))
    if stats["photos"]:
        started = analysis.start_analysis(db, manager, image_ids=None)
        factory = get_session_factory()

        def run_now(job_id: uuid.UUID) -> None:
            with factory() as worker_db:
                analysis.run_job(worker_db, job_id)

        analysis.queue_jobs(db, started.jobs, run_now)
        db.expire_all()

    return _review_day(db, clock, people, project, day, today, rng, manager, reviewers, stats)


def _progress_inspections(db: Session, clock: FakeClock, people: dict[str, list[User]], project: Project, day: date) -> None:
    """Planned inspections move on over the following days: visited, and some resolved."""
    rng = random.Random(f"insp-{project.id}-{day}")
    open_findings = list(db.scalars(select(Finding).where(Finding.project_id == project.id, Finding.review_status == "verified", Finding.inspection_status != "resolved")))
    for finding in open_findings:
        current = inspections.open_inspection(db, finding.id)
        if current is None or current.created_at.date() >= day:
            continue
        owner = next((u for u in people["collector"] if u.id == current.owner_user_id), people["collector"][0])
        collector = load_project_context(db, owner, project.id)
        if current.status == "planned" and rng.random() < 0.45:
            clock.set(day, 10, rng.randint(0, 59))
            inspections.record(db, collector, finding, current.id, InspectionUpdate(status="inspected", outcome_note="Checked on site."))
        elif current.status == "inspected" and rng.random() < 0.5:
            clock.set(day, 11, rng.randint(0, 59))
            inspections.record(db, collector, finding, current.id, InspectionUpdate(status="resolved", outcome_note="Repaired."))


def build_history(db: Session, days: int = 30, today: date | None = None, since: date | None = None, photos: Path | None = None) -> dict[str, int]:
    today = today or date.today()
    if since is not None:
        days = (today - since).days
    if days < 1 or days > 366:
        raise CommandError("Choose a start date between 1 and 366 days ago.")
    org_ids = set(db.scalars(select(Project.organization_id).where(Project.partner_reference.like(PARTNER_PREFIX + "%"), Project.deleted_at.is_(None))))
    if not org_ids:
        raise CommandError("The sample projects do not exist. Run `python -m app.demo_data` first.")
    if len(org_ids) > 1:
        raise CommandError("The sample projects exist in more than one organization; nothing was changed.")
    org = db.get(Organization, org_ids.pop())
    assert org is not None
    people = _people(db)
    areas = {a.name: a for a in demo_data.ALL_PROJECTS}
    projects = list(db.scalars(select(Project).where(Project.organization_id == org.id, Project.partner_reference.like(PARTNER_PREFIX + "%"), Project.deleted_at.is_(None)).order_by(Project.partner_reference)))
    if not projects:
        raise CommandError("No sample projects found. Run `python -m app.demo_data` first.")
    files = photo_files(photos)
    total = {"days": 0, "photos": 0, "verified": 0, "rejected": 0, "field_check": 0, "inspections": 0}
    with FakeClock() as clock:
        for offset in range(days, -1, -1):
            day = today - timedelta(days=offset)
            progress = 1 - offset / days
            did_any = False
            for number, project in enumerate(projects, start=1):
                if day in _days_done(db, project.id):
                    continue
                stats = _fill_day(db, clock, people, project, number, areas[project.name], day, progress, today, files)
                _progress_inspections(db, clock, people, project, day)
                for key, value in stats.items():
                    total[key] += value
                did_any = True
            if did_any:
                total["days"] += 1
                print(f"  {day}: done", flush=True)
    return total


def repair_analysis(db: Session, today: date | None = None) -> dict[str, int]:
    """Analyse sample photos whose analysis failed (for example while the storage refused reads), then do that day's reviews.

    Each photo is handled on the day written in its file name, so the dates stay right. Stops at the first storage problem;
    run it again later to continue."""
    from app.models import AnalysisJob

    today = today or date.today()
    people = _people(db)
    projects = {p.id: p for p in db.scalars(select(Project).where(Project.partner_reference.like(PARTNER_PREFIX + "%"), Project.deleted_at.is_(None)))}
    rows = db.execute(
        select(AnalysisJob.id, Image.project_id, Image.original_filename, Image.storage_key)
        .join(Image, Image.id == AnalysisJob.image_id)
        .where(Image.project_id.in_(list(projects)), Image.original_filename.like(PREFIX + "%"), AnalysisJob.status != "completed")
    ).all()
    present = [row for row in rows if _file_exists(row[3])]
    skipped = len(rows) - len(present)
    if skipped:
        print(f"{skipped} of {len(rows)} photos are skipped: their file is not on this computer's storage (still in the old Backblaze bucket, or lost).", flush=True)
    if not present:
        print("Nothing can be analysed yet. Copy the files first with scripts\\storage-move.bat, then run this again.", flush=True)
        return {"days": 0, "analysed": 0, "failed": skipped, "verified": 0, "rejected": 0, "field_check": 0, "inspections": 0}
    rows = present
    by_day: dict[tuple[date, uuid.UUID], list[uuid.UUID]] = {}
    for job_id, project_id, name, _key in rows:
        by_day.setdefault((date.fromisoformat(name[len(PREFIX) : len(PREFIX) + 10]), project_id), []).append(job_id)
    stats = {"days": 0, "analysed": 0, "failed": skipped, "verified": 0, "rejected": 0, "field_check": 0, "inspections": 0}
    factory = get_session_factory()
    print(f"{len(rows)} photos still without analysis, on {len(by_day)} project-days.", flush=True)
    with FakeClock() as clock:
        for (day, project_id), job_ids in sorted(by_day.items(), key=lambda item: (item[0][0], str(item[0][1]))):
            project = projects[project_id]
            clock.set(day, 11, 5)
            for job_id in job_ids:
                job = db.get(AnalysisJob, job_id)
                job.status, job.failure_reason, job.finished_at = "queued", None, None
                db.commit()
                try:
                    with factory() as worker_db:
                        analysis.run_job(worker_db, job_id)
                except StorageUnavailableError as error:
                    db.rollback()
                    print(f"STOPPED: {error} Fix the storage (or copy the files with scripts\\storage-move.bat) and run this again.", flush=True)
                    return stats
                db.expire_all()
                if db.get(AnalysisJob, job_id).status == "completed":
                    stats["analysed"] += 1
                else:
                    stats["failed"] += 1
            rng = random.Random(f"{project.id}-{day}-repair")
            manager = load_project_context(db, rng.choice(people["manager"]), project.id)
            reviewers = [load_project_context(db, u, project.id) for u in people["reviewer"]]
            day_stats = _review_day(db, clock, people, project, day, today, rng, manager, reviewers, {"photos": 0, "verified": 0, "rejected": 0, "field_check": 0, "inspections": 0})
            _progress_inspections(db, clock, people, project, day)
            for key in ("verified", "rejected", "field_check", "inspections"):
                stats[key] += day_stats[key]
            stats["days"] += 1
            print(f"  {day} {project.name[:40]}: analysed", flush=True)
    return stats


def add_photo_batch(db: Session, folder: Path, total: int, since: date, today: date | None = None, file_offset: int = 0) -> dict[str, int]:
    """Adds `total` extra photos from a folder over all sample projects and all days since `since` (more on weekdays, more
    towards today). Each photo is used once; the AI looks at them and the reviewers work through the suggestions, day by day.
    Safe to run again: it counts what is already there and only adds what is missing (so an interrupted run resumes)."""
    today = today or date.today()
    files = photo_files(folder)
    files = random.Random(7).sample(files, len(files))  # mixed order, the same every run
    if len(files) < total:
        print(f"Only {len(files)} photos in {folder}; adding that many instead of {total}.")
        total = len(files)
    org_ids = set(db.scalars(select(Project.organization_id).where(Project.partner_reference.like(PARTNER_PREFIX + "%"), Project.deleted_at.is_(None))))
    if len(org_ids) != 1:
        raise CommandError("Expected the sample projects in exactly one organization. Run `python -m app.demo_data` first.")
    people = _people(db)
    areas = {a.name: a for a in demo_data.ALL_PROJECTS}
    projects = list(db.scalars(select(Project).where(Project.organization_id == org_ids.pop(), Project.partner_reference.like(PARTNER_PREFIX + "%"), Project.deleted_at.is_(None)).order_by(Project.partner_reference)))
    days = [since + timedelta(days=i) for i in range((today - since).days + 1)]
    pairs = [(day, number, project) for day in days for number, project in enumerate(projects, start=1)]
    weights = []
    for day, number, project in pairs:
        progress = (day - since).days / max(1, len(days) - 1)
        busy = 0.35 if day.weekday() >= 5 else 1.0
        weights.append(busy * (0.7 + 0.6 * progress) * (0.8 + 0.4 * random.Random(f"w-{project.id}").random()))
    scale = total / sum(weights)
    targets = [int(w * scale) for w in weights]
    order = sorted(range(len(pairs)), key=lambda i: -(weights[i] * scale - targets[i]))
    for i in order[: total - sum(targets)]:
        targets[i] += 1  # the leftover photos go to the pairs that lost the most by rounding down

    have: dict[tuple[uuid.UUID, date], int] = {}
    for project_id, name in db.execute(select(Image.project_id, Image.original_filename).where(Image.original_filename.like(FIELD_PREFIX + "%"))):
        key = (project_id, date.fromisoformat(name[len(FIELD_PREFIX) : len(FIELD_PREFIX) + 10]))
        have[key] = have.get(key, 0) + 1

    stats = {"photos": 0, "verified": 0, "rejected": 0, "field_check": 0, "inspections": 0}
    factory = get_session_factory()
    start = 0
    with FakeClock() as clock:
        last_day = None
        for (day, number, project), target in zip(pairs, targets):
            first = start
            start += target
            existing = have.get((project.id, day), 0)
            if target <= existing:
                continue
            rng = random.Random(f"{project.id}-{day}-field-{existing}")
            collectors = [load_project_context(db, u, project.id) for u in people["collector"]]
            manager = load_project_context(db, rng.choice(people["manager"]), project.id)
            reviewers = [load_project_context(db, u, project.id) for u in people["reviewer"]]
            area = areas[project.name]
            new_ids = []
            for k in range(existing, target):
                clock.set(day, 8 + k % 4, rng.randint(0, 59))
                data = real_photo(files[(first + k + file_offset) % len(files)], number * 1_000_000 + day.toordinal() * 400 + k, area.point(rng), day)
                outcome = _upload_with_retries(db, rng.choice(collectors), data, f"{FIELD_PREFIX}{day}-{number}-{k + 1}.jpg")
                new_ids.append(outcome.image.id)
                stats["photos"] += 1
            clock.set(day, 11, rng.randint(0, 40))

            def run_now(job_id: uuid.UUID) -> None:
                with factory() as worker_db:
                    analysis.run_job(worker_db, job_id)

            started = analysis.start_analysis(db, manager, image_ids=new_ids)
            analysis.queue_jobs(db, started.jobs, run_now)
            db.expire_all()
            day_stats = _review_day(db, clock, people, project, day, today, rng, manager, reviewers, {"photos": 0, "verified": 0, "rejected": 0, "field_check": 0, "inspections": 0})
            _progress_inspections(db, clock, people, project, day)
            for key in ("verified", "rejected", "field_check", "inspections"):
                stats[key] += day_stats[key]
            if day != last_day:
                last_day = day
                print(f"  {day}: photos added ({stats['photos']} so far)", flush=True)
    return stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.demo_history", description=__doc__.split("\n")[0])
    parser.add_argument("--days", type=int, default=30, help="how many days back to fill (default 30)")
    parser.add_argument("--since", type=date.fromisoformat, help="first day to fill, YYYY-MM-DD (used instead of --days)")
    parser.add_argument("--photos", type=Path, help="folder of road photos (jpg/png) to use instead of drawn pictures")
    parser.add_argument("--bulk-photos", type=Path, help="folder with many photos to spread over all sample projects and days (use with --total and --since)")
    parser.add_argument("--total", type=int, default=10000, help="how many photos --bulk-photos adds (default 10000)")
    parser.add_argument("--daily", action="store_true", help="add ONE day (--day, default today) with --total photos over all sample projects, with analysis, reviews and inspections")
    parser.add_argument("--day", type=date.fromisoformat, help="the day for --daily (YYYY-MM-DD, default today)")
    parser.add_argument("--repair-analysis", action="store_true", help="analyse the photos whose analysis failed, then do their reviews")
    args = parser.parse_args(argv)
    if args.daily:
        if not args.bulk_photos:
            print("Error: --daily needs --bulk-photos <folder>.", file=sys.stderr)
            return 1
        day = args.day or date.today()
        try:
            with get_session_factory()() as db:
                total = add_photo_batch(db, args.bulk_photos, args.total, day, today=day, file_offset=day.toordinal() * args.total)
        except CommandError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        print(f"Day {day} done: {total['photos']} photos added, {total['verified']} verified, {total['rejected']} rejected, {total['field_check']} need a field check, {total['inspections']} inspections planned.")
        return 0
    if args.bulk_photos:
        try:
            with get_session_factory()() as db:
                total = add_photo_batch(db, args.bulk_photos, args.total, args.since or date(2026, 11, 1))
        except CommandError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        print(f"Bulk photos done: {total['photos']} added, {total['verified']} verified, {total['rejected']} rejected, {total['field_check']} need a field check, {total['inspections']} inspections planned.")
        return 0
    if args.repair_analysis:
        try:
            with get_session_factory()() as db:
                total = repair_analysis(db)
        except CommandError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        print(f"Repair done: {total['analysed']} photos analysed, {total['failed']} still failing, {total['verified']} verified, {total['rejected']} rejected, {total['field_check']} need a field check, {total['inspections']} inspections planned.")
        return 0
    try:
        with get_session_factory()() as db:
            print("Adding daily history (days already filled are skipped):")
            total = build_history(db, args.days, since=args.since, photos=args.photos)
    except CommandError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(
        f"Done. {total['days']} days added: {total['photos']} photos, {total['verified']} verified, {total['rejected']} rejected, "
        f"{total['field_check']} need a field check, {total['inspections']} inspections planned."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
