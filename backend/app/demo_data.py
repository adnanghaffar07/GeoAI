"""Fill the app with sample data data, for demonstrations and manual testing.

(Uses `random` only to draw dummy pictures and positions: not for anything secret.)

Run once (it asks for the password of the demo users):

    docker compose exec api python -m app.demo_data

It creates a separate organization "Regional Pavement Survey Program" with users in every role, 3 projects
in areas the software covers (Naperville, Illinois; Little Rock and Fayetteville, Arkansas) with 5 generated
road photos each, AI analysis (test detector), reviews, inspection priority, inspections and reports.
(The first sample set was in San Francisco; remove it with `--remove-old-sample`.) It goes through the same service code as the
app, so every rule (permissions, history, versions) applies.

Everything here is made up: the photos are drawn by this script and their GPS positions are
placed inside the demo areas. Nothing is real data. Running it a second time is refused, so
nothing is duplicated.
"""

import argparse
import getpass
import io
import math
import os
import random
import secrets
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from datetime import date, timedelta
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
from PIL.TiffImagePlugin import IFDRational
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.cli import CommandError, create_organization
from app.core.auth import OrgContext, ProjectContext, load_org_context, load_project_context
from app.core.database import get_session_factory
from app.core.security import PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH, hash_password
from app.models import Finding, Organization, OrganizationMembership, Project, User
from app.schemas.findings import ManualFindingCreate, ReviewRequest
from app.schemas.images import LatLon
from app.schemas.priority import (
    InspectionPlan,
    InspectionReopen,
    InspectionUpdate,
    PriorityConfigIn,
)
from app.schemas.projects import ProjectCreate
from app.schemas.reports import ReportFilters, ReportRequest
from app.services import analysis, findings, images, inspections, priority, projects, reports

ORG_NAME = "Regional Pavement Survey Program"
PARTNER_PREFIX = "RPS-"  # project references look like RPS-2026-001 (Regional Pavement Survey)
LEGACY_SAMPLE_PREFIX = "SAMPLE-"  # the references used until 2026-12-16; add_county_projects renames them
# Earlier sample sets that `--remove-old-sample` removes: (partner reference start, project name start; "" = any name).
# The very first set used "DEMO-1..3" with names "DEMO - ..."; the second was the San Francisco set "SF-001..003".
def reference(number: int) -> str:
    """The partner reference of sample project number `number`, e.g. RPS-2026-004."""
    return f"{PARTNER_PREFIX}2026-{number:03d}"


LEGACY_PREFIX = "SF-"
LEGACY_SETS = (("SF-", ""), ("DEMO-", "DEMO - "))
EMAIL_DOMAIN = "pavement-program.example"
PEOPLE = {
    # key: (name, org role, project roles)
    "admin": ("Dana Whitfield", "org_admin", []),
    "manager": ("Maya Ortiz", "org_member", ["project_manager"]),
    "manager2": ("Tomas Reyes", "org_member", ["project_manager"]),
    "reviewer": ("Ravi Menon", "org_member", ["technical_reviewer"]),
    "reviewer2": ("Priya Nair", "org_member", ["technical_reviewer"]),
    "reviewer3": ("Marcus Doyle", "org_member", ["technical_reviewer"]),
    "collector": ("Cole Bennett", "org_member", ["field_collector"]),
    "collector2": ("Aisha Rahman", "org_member", ["field_collector"]),
    "collector3": ("Diego Alvarez", "org_member", ["field_collector"]),
    "collector4": ("Hannah Brooks", "org_member", ["field_collector"]),
    "collector5": ("Samuel Okafor", "org_member", ["field_collector"]),
    "viewer": ("Vera Lindqvist", "org_member", ["viewer"]),
    "viewer2": ("Jonas Weber", "org_member", ["viewer"]),
}
TYPES = ["pothole", "surface_cracking", "pavement_deterioration"]


@dataclass
class Area:
    name: str
    road_category: str | None
    west: float
    south: float
    east: float
    north: float

    def polygon(self) -> dict[str, Any]:
        w, s, e, n = self.west, self.south, self.east, self.north
        return {"type": "Polygon", "coordinates": [[[w, s], [e, s], [e, n], [w, n], [w, s]]]}

    def point(self, rng: random.Random) -> tuple[float, float]:
        """A made-up position inside the area (latitude, longitude)."""
        return (
            rng.uniform(self.south + 0.0005, self.north - 0.0005),
            rng.uniform(self.west + 0.0005, self.east - 0.0005),
        )


# Small made-up survey boxes inside three areas the road-risk software covers (made-up positions, not real survey work).
PROJECTS = [
    Area("Naperville Arterial Pavement Condition Survey - Downtown Corridor", "arterial", -88.1560, 41.7790, -88.1440, 41.7880),
    Area("Little Rock Residential Street Assessment - Hillcrest", "local", -92.3100, 34.7470, -92.2980, 34.7560),
    Area("Fayetteville Downtown Roadway Inspection Program", None, -94.1620, 36.0590, -94.1520, 36.0670),
]

# Added 2026-12-16 (team lead: "add Kane County and 10 more Illinois counties"): one small made-up survey box in a main city of each county.
# Reference numbers continue after the first three (SAMPLE-004 ...). Built only with `--add-county-projects`.
COUNTY_PROJECTS = [
    Area("Kane County Pavement Condition Survey - Elgin Core Streets", "arterial", -88.2880, 42.0320, -88.2780, 42.0390),
    Area("Winnebago County Roadway Assessment - Rockford Downtown", "local", -89.1000, 42.2680, -89.0900, 42.2750),
    Area("Sangamon County Pavement Inspection - Springfield Downtown", "arterial", -89.6500, 39.7960, -89.6400, 39.8030),
    Area("Peoria County Street Condition Survey - Downtown Peoria", "local", -89.5950, 40.6900, -89.5850, 40.6970),
    Area("McLean County Roadway Condition Survey - Downtown Bloomington", "arterial", -89.0000, 40.4810, -88.9900, 40.4880),
    Area("Champaign County Street Assessment - Downtown Champaign", "local", -88.2490, 40.1130, -88.2390, 40.1200),
    Area("Madison County Arterial Road Inspection - Edwardsville", "arterial", -89.9590, 38.8080, -89.9490, 38.8150),
    Area("St. Clair County Residential Road Survey - Downtown Belleville", "local", -89.9900, 38.5170, -89.9800, 38.5240),
    Area("DeKalb County Pavement Assessment - Downtown DeKalb", "arterial", -88.7560, 41.9260, -88.7460, 41.9330),
    Area("Rock Island County Street Condition Survey - Downtown Rock Island", "local", -90.5850, 41.5060, -90.5750, 41.5130),
    Area("Kankakee County Roadway Inspection - Downtown Kankakee", None, -87.8670, 41.1165, -87.8570, 41.1235),
]
ALL_PROJECTS = PROJECTS + COUNTY_PROJECTS
# The first three projects were first built with these plainer names and SAMPLE-00N references; add_county_projects renames them.
OLD_NAMES = {
    "Naperville Arterial Pavement Condition Survey - Downtown Corridor": "Naperville, Illinois - downtown arterials",
    "Little Rock Residential Street Assessment - Hillcrest": "Little Rock, Arkansas - Hillcrest residential roads",
    "Fayetteville Downtown Roadway Inspection Program": "Fayetteville, Arkansas - downtown survey",
}


# ----------------------------------------------------------------- generated photos
def _dms(value: float) -> tuple[IFDRational, IFDRational, IFDRational]:
    value = abs(value)
    degrees = int(value)
    minutes = int((value - degrees) * 60)
    seconds = round(((value - degrees) * 60 - minutes) * 60, 4)
    return IFDRational(degrees), IFDRational(minutes), IFDRational(seconds)


def road_photo(seed: int, *, gps: tuple[float, float] | None, kind: str = "normal") -> bytes:
    """A drawn road photo: asphalt, lane markings, cracks and potholes. Dummy data only."""
    rng = random.Random(seed)
    width, height = 1280, 960
    photo = Image.new("RGB", (width, height), (108, 110, 112))
    draw = ImageDraw.Draw(photo)
    # Asphalt grain.
    for _ in range(26000):
        x, y = rng.randrange(width), rng.randrange(height)
        shade = rng.randint(70, 150)
        draw.point((x, y), fill=(shade, shade, shade + rng.randint(-4, 4)))
    # Sky band and kerb, so it looks like a road photo taken from a car.
    draw.rectangle((0, 0, width, 250), fill=(176, 200, 222))
    draw.polygon([(0, 250), (width, 250), (width, 300), (0, 330)], fill=(150, 146, 136))
    # Lane markings in perspective.
    for i in range(6):
        top = 330 + i * 110
        draw.polygon(
            [
                (630 - 4 - i * 3, top),
                (650 + 4 + i * 3, top),
                (655 + 6 + i * 4, top + 60),
                (625 - 6 - i * 4, top + 60),
            ],
            fill=(232, 196, 40),
        )
    # Cracks.
    for _ in range(rng.randint(2, 5)):
        x, y = rng.randint(80, width - 80), rng.randint(380, height - 60)
        points = [(x, y)]
        for _ in range(rng.randint(6, 14)):
            x += rng.randint(-40, 40)
            y += rng.randint(-25, 25)
            points.append((x, y))
        draw.line(points, fill=(38, 38, 40), width=rng.randint(2, 5))
    # Potholes.
    for _ in range(rng.randint(1, 3)):
        cx, cy = rng.randint(150, width - 150), rng.randint(450, height - 120)
        rx, ry = rng.randint(50, 120), rng.randint(25, 60)
        draw.ellipse((cx - rx - 8, cy - ry - 6, cx + rx + 8, cy + ry + 6), fill=(140, 136, 128))
        draw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(48, 46, 44))
        for _ in range(12):
            angle = rng.uniform(0, 2 * math.pi)
            px, py = cx + math.cos(angle) * rx * 0.6, cy + math.sin(angle) * ry * 0.6
            draw.ellipse((px - 6, py - 4, px + 6, py + 4), fill=(80, 78, 74))
    # Fine grain over the whole road, like real asphalt texture (keeps sharp photos sharp).
    pixels = np.asarray(photo, dtype=np.int16)
    noise = np.random.default_rng(seed).integers(-38, 39, size=pixels.shape[:2], dtype=np.int16)
    photo = Image.fromarray(np.clip(pixels + noise[:, :, None], 0, 255).astype(np.uint8))
    if kind == "blurry":
        photo = photo.filter(ImageFilter.GaussianBlur(14))
    elif kind == "dark":
        photo = ImageEnhance.Brightness(photo).enhance(0.07)

    exif = Image.Exif()
    exif[0x010F] = "DEMO camera"  # make: kept as it was, because the stand-in detector's made-up results depend on the file bytes (hidden metadata, never shown)
    if gps is not None:
        latitude, longitude = gps
        exif.get_ifd(0x8825).update(
            {
                1: "N" if latitude >= 0 else "S",
                2: _dms(latitude),
                3: "E" if longitude >= 0 else "W",
                4: _dms(longitude),
            }
        )
    taken = date.today() - timedelta(days=rng.randint(1, 20))
    exif.get_ifd(0x8769)[0x9003] = (
        f"{taken:%Y:%m:%d} {rng.randint(8, 17):02d}:{rng.randint(0, 59):02d}:00"
    )
    exif.get_ifd(0x8769)[0x9011] = "-07:00"
    buffer = io.BytesIO()
    photo.save(buffer, format="JPEG", quality=88, exif=exif)
    return buffer.getvalue()


def evidence_photo(seed: int) -> bytes:
    """A drawn "after repair" photo for a resolved inspection."""
    rng = random.Random(seed)
    photo = Image.new("RGB", (800, 600), (96, 98, 100))
    draw = ImageDraw.Draw(photo)
    for _ in range(9000):
        shade = rng.randint(70, 130)
        draw.point((rng.randrange(800), rng.randrange(600)), fill=(shade, shade, shade))
    draw.ellipse((260, 230, 540, 380), fill=(40, 40, 42))  # fresh patch
    buffer = io.BytesIO()
    photo.save(buffer, format="JPEG", quality=85)
    return buffer.getvalue()


# ----------------------------------------------------------------- helpers
class Demo:
    def __init__(self, db: Session, password: str, admin_email: str | None = None) -> None:
        self.db = db
        self.password = password
        self.admin_email = admin_email
        self.users: dict[str, User] = {}
        self.log: list[str] = []
        self.photo_files: list[Any] = []  # road photos to use instead of drawn pictures (set by add_county_projects)
        self.reused_users = False  # True when the sample users already existed (their password is then unchanged)

    def say(self, text: str) -> None:
        print(f"  - {text}")

    def org_ctx(self, key: str) -> OrgContext:
        return load_org_context(self.db, self.users[key], self.org.id)

    def ctx(self, key: str, project_id: uuid.UUID) -> ProjectContext:
        return load_project_context(self.db, self.users[key], project_id)

    # people -------------------------------------------------------------
    def create_people(self) -> None:
        """Create the sample organization and its users, or (with an admin email) add the sample users to the organization
        that person already administers, so the sample projects appear in their own account."""
        if self.admin_email:
            self._join_existing_organization()
        else:
            create_organization(
                self.db,
                name=ORG_NAME,
                admin_email=f"admin@{EMAIL_DOMAIN}",
                admin_name=PEOPLE["admin"][0],
                admin_password=self.password,
            )
            org = self.db.scalar(select(Organization).where(Organization.name == ORG_NAME))
            assert org is not None
            self.org = org
            self.users["admin"] = self.db.scalar(
                select(User).where(User.email == f"admin@{EMAIL_DOMAIN}")
            )  # type: ignore[assignment]
        for key, (name, org_role, _) in PEOPLE.items():
            if key == "admin":
                continue
            user = self.db.scalar(select(User).where(User.email == f"{key}@{EMAIL_DOMAIN}"))
            if user is None:
                user = User(
                    email=f"{key}@{EMAIL_DOMAIN}",
                    full_name=name,
                    password_hash=hash_password(self.password),
                )
                self.db.add(user)
                self.db.flush()
            else:
                self.reused_users = True
            already_member = self.db.scalar(
                select(OrganizationMembership).where(
                    OrganizationMembership.organization_id == self.org.id,
                    OrganizationMembership.user_id == user.id,
                )
            )
            if already_member is None:
                self.db.add(
                    OrganizationMembership(organization_id=self.org.id, user_id=user.id, org_role=org_role)
                )
            self.users[key] = user
        self.db.commit()
        self.say(f"organization '{self.org.name}' with {len(PEOPLE)} users")

    def _join_existing_organization(self) -> None:
        email = (self.admin_email or "").strip().lower()
        admin = self.db.scalar(select(User).where(func.lower(User.email) == email))
        if admin is None:
            raise CommandError(f"No account with the email {email}.")
        membership = self.db.scalar(
            select(OrganizationMembership).where(
                OrganizationMembership.user_id == admin.id, OrganizationMembership.org_role == "org_admin"
            )
        )
        if membership is None:
            raise CommandError(f"{email} is not an organization administrator.")
        org = self.db.get(Organization, membership.organization_id)
        assert org is not None
        self.org = org
        self.users["admin"] = admin

    # one project ----------------------------------------------------------
    def create_project(self, number: int, area: Area) -> uuid.UUID:
        project = projects.create_project(
            self.db,
            self.org_ctx("admin"),
            ProjectCreate(
                name=area.name,
                boundary=area.polygon(),
                finding_type_keys=TYPES,
                reviewer_user_ids=[u.id for k, u in self.users.items() if k.startswith("reviewer")],
                road_category=area.road_category,
                survey_start=date.today() - timedelta(days=21),
                survey_end=date.today() + timedelta(days=30),
                partner_reference=reference(number),
            ),
        )
        self.db.commit()
        admin_ctx = self.ctx("admin", project.id)
        for key, (_, _, project_roles) in PEOPLE.items():
            if key == "admin" or key.startswith("reviewer"):  # reviewers were added with the project
                continue
            for role in project_roles:
                projects.add_project_member(self.db, admin_ctx, self.users[key].id, role)
        self.db.commit()
        return project.id

    def upload_photos(self, number: int, project_id: uuid.UUID, area: Area) -> None:
        """5 photos by the field collector: 3 with GPS, 1 without (location picked later),
        and 1 without GPS that is blurry or dark (left without a location, flagged)."""
        rng = random.Random(number * 100)
        ctx = self.ctx("collector", project_id)
        plan = [
            ("normal", True),
            ("normal", True),
            ("normal", True),
            ("normal", False),
            ("blurry" if number % 2 else "dark", False),
        ]
        picked = None
        for index, (kind, has_gps) in enumerate(plan, start=1):
            gps = area.point(rng) if has_gps else None
            if self.photo_files:
                from app.demo_history import real_photo  # imported here: demo_history imports this module

                chosen = self.photo_files[(number * 5 + index) % len(self.photo_files)]
                data = real_photo(chosen, number * 10 + index, gps, date.today())
            else:
                data = road_photo(number * 10 + index, gps=gps, kind=kind)
            outcome = images.upload_image(
                self.db,
                ctx,
                upload=io.BytesIO(data),
                filename=f"survey-street-{number}-{index}.jpg",
                device_location=None,
            )
            if index == 4:
                picked = outcome.image
        if picked is not None:  # the collector picks where photo 4 was taken
            lat, lon = area.point(rng)
            images.set_location(self.db, ctx, picked, LatLon(latitude=lat, longitude=lon))
            self.db.commit()

    def analyse(self, project_id: uuid.UUID) -> None:
        outcome = analysis.start_analysis(self.db, self.ctx("manager", project_id), image_ids=None)
        # Run the jobs here instead of through the queue (same code as the worker).
        session_factory = get_session_factory()

        def run_now(job_id: uuid.UUID) -> None:
            with session_factory() as worker_db:
                analysis.run_job(worker_db, job_id)

        analysis.queue_jobs(self.db, outcome.jobs, run_now)
        self.db.expire_all()

    def review(
        self, project_id: uuid.UUID, decisions: list[tuple[str, dict[str, Any]]]
    ) -> list[Finding]:
        """Apply decisions to the AI suggestions in order; the rest stay unreviewed."""
        ctx = self.ctx("reviewer", project_id)
        todo = list(
            self.db.scalars(
                select(Finding)
                .where(Finding.project_id == project_id, Finding.origin == "ai")
                .order_by(Finding.created_at, Finding.detection_index)
            )
        )
        done = []
        for finding, (action, fields) in zip(todo, decisions, strict=False):
            body = {"action": action, "version": finding.version, **fields}
            if action == "verify" and "type_key" not in fields:
                body["type_key"] = finding.predicted_type_key
            done.append(findings.review(self.db, ctx, finding.id, ReviewRequest(**body)))
        return done


def _save_password(password: str) -> None:
    """Keep a created password in a file (not committed), written only after the users exist, so a failed run never overwrites it."""
    from pathlib import Path

    path = Path.cwd() / "sample-users-password.txt"
    path.write_text(
        f"Password of the sample users (manager, reviewer, collector, viewer ...@{EMAIL_DOMAIN}):\n{password}\n",
        encoding="utf-8",
    )
    print(f"  The password of the sample users is saved in {path.name} (in the backend folder).")


def _ask_password(typed: bool = False) -> str:
    from_env = os.environ.get("DEMO_PASSWORD")
    if from_env:
        return from_env
    if not typed:
        return secrets.token_urlsafe(18)
    first = getpass.getpass("Password for ALL sample users: ")
    second = getpass.getpass("Repeat the password: ")
    if first != second:
        raise CommandError("The two passwords do not match.")
    return first


def remove_sample_projects(
    db: Session, admin_email: str, sets: tuple[tuple[str, str], ...] = LEGACY_SETS
) -> int:
    """Delete the earlier sample projects (San Francisco "SF-..." and the very first "DEMO - ..." set) in the
    organization that `admin_email` administers. A set is matched by partner reference AND, where given, by the start of
    the project name, so a project of the user's own is never caught. It is the same delete as in the app: the projects
    disappear for everyone, nothing is erased from storage. Returns how many projects were removed."""
    email = admin_email.strip().lower()
    admin = db.scalar(select(User).where(func.lower(User.email) == email))
    if admin is None:
        raise CommandError(f"No account with the email {email}.")
    membership = db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.user_id == admin.id, OrganizationMembership.org_role == "org_admin"
        )
    )
    if membership is None:
        raise CommandError(f"{email} is not an organization administrator.")
    todo: list[Project] = []
    for prefix, name_start in sets:
        todo.extend(
            db.scalars(
                select(Project)
                .where(
                    Project.organization_id == membership.organization_id,
                    Project.partner_reference.like(prefix + "%"),
                    Project.name.like(name_start + "%"),
                    Project.deleted_at.is_(None),
                )
                .order_by(Project.partner_reference)
            )
        )
    for project in todo:
        name = project.name
        projects.delete_project(db, load_project_context(db, admin, project.id), name)
        db.commit()
        print(f"  - removed sample project '{name}'")
    if not todo:
        print("  No old sample projects to remove.")
    return len(todo)


def build(db: Session, password: str, admin_email: str | None = None) -> bool:
    """Create the sample set. Returns True when the sample users already existed (their password is then unchanged)."""
    if not PASSWORD_MIN_LENGTH <= len(password) <= PASSWORD_MAX_LENGTH:
        raise CommandError(
            f"Password must be {PASSWORD_MIN_LENGTH}-{PASSWORD_MAX_LENGTH} characters."
        )
    if admin_email is None and db.scalar(select(Organization.id).where(Organization.name == ORG_NAME)) is not None:
        raise CommandError(
            f"The '{ORG_NAME}' sample organization already exists; nothing was changed."
        )
    if (
        db.scalar(
            select(Project.id).where(
                Project.partner_reference.like(PARTNER_PREFIX + "%"), Project.deleted_at.is_(None)
            )
        )
        is not None
    ):
        raise CommandError("The sample projects already exist; nothing was changed.")
    demo = Demo(db, password, admin_email)
    print("Creating demo data (all sample data):")
    demo.create_people()

    project_ids = []
    for number, area in enumerate(PROJECTS, start=1):
        project_id = demo.create_project(number, area)
        demo.upload_photos(number, project_id, area)
        demo.analyse(project_id)
        project_ids.append(project_id)
        demo.say(f"project '{area.name}': 5 photos uploaded and analysed")

    # Project 1: a full review, priority settings v2, inspections and reports.
    p1 = project_ids[0]
    reviewed = demo.review(
        p1,
        [
            ("verify", {"severity_key": "high", "notes": "Deep pothole in the right lane."}),
            ("verify", {"severity_key": "medium", "type_key": "surface_cracking"}),
            ("verify", {"severity_key": "low"}),
            ("reject", {"reason": "Shadow from a tree, not damage."}),
            ("needs_field_check", {"reason": "Photo too far away to judge."}),
        ],
    )
    if reviewed and reviewed[0].location_quality != "missing":
        first = reviewed[0]
        moved = LatLon(latitude=PROJECTS[0].south + 0.004, longitude=PROJECTS[0].west + 0.005)
        findings.review(
            db,
            demo.ctx("reviewer", p1),
            first.id,
            ReviewRequest(
                action="edit",
                version=first.version,
                corrected_location=moved,
                reason="Pin moved to the exact spot.",
            ),
        )
    manual = findings.create_manual(
        db,
        demo.ctx("collector", p1),
        ManualFindingCreate(
            type_key="sidewalk_observation",
            notes="Raised sidewalk slab near the bus stop, trip hazard.",
            location=LatLon(latitude=PROJECTS[0].south + 0.006, longitude=PROJECTS[0].west + 0.004),
        ),
    )
    findings.review(
        db,
        demo.ctx("reviewer", p1),
        manual.id,
        ReviewRequest(
            action="verify",
            version=manual.version,
            type_key="sidewalk_observation",
            severity_key="medium",
        ),
    )
    counts = {
        status: sum(1 for f in reviewed if f.review_status == status)
        for status in ("verified", "rejected", "needs_field_check")
    }
    demo.say(
        f"project 1: {counts['verified']} AI suggestions verified, {counts['rejected']} rejected, "
        f"{counts['needs_field_check']} needs field check, 1 sidewalk observation verified"
    )

    priority.save_config(
        db,
        demo.ctx("manager", p1),
        PriorityConfigIn(
            weights={"severity": 0.6, "road_category": 0.25, "facility_proximity": 0.15},
            severity_points={"low": 30, "medium": 65, "high": 100},
            road_category_points={"arterial": 100, "collector": 70, "local": 40, "other": 20},
            facility_types=["school", "hospital"],
            facility_radius_m=250,
            is_placeholder=True,
        ),
    )
    verified = list(
        db.scalars(
            select(Finding).where(Finding.project_id == p1, Finding.review_status == "verified")
        )
    )
    project_1 = demo.ctx("manager", p1).project
    _, scores = priority.scores_for(db, project_1, verified)
    ranked = sorted(verified, key=lambda f: -scores[f.id][0])
    demo.say("project 1: priority settings version 2 saved, scores calculated")

    manager = demo.ctx("manager", p1)
    collector_id = demo.users["collector"].id
    soon = date.today() + timedelta(days=7)
    if len(ranked) >= 1:
        inspections.plan(
            db, manager, ranked[0], InspectionPlan(owner_user_id=collector_id, planned_date=soon)
        )
    if len(ranked) >= 2:
        done = inspections.plan(
            db,
            manager,
            ranked[1],
            InspectionPlan(owner_user_id=collector_id, planned_date=date.today()),
        )
        collector = demo.ctx("collector", p1)
        inspections.record(
            db,
            collector,
            ranked[1],
            done.id,
            InspectionUpdate(status="inspected", outcome_note="Crack confirmed on site."),
        )
        inspections.add_evidence(db, collector, done.id, io.BytesIO(evidence_photo(7)))
        inspections.record(
            db,
            collector,
            ranked[1],
            done.id,
            InspectionUpdate(status="resolved", outcome_note="Sealed the crack."),
        )
    if len(ranked) >= 3:
        old = inspections.plan(
            db,
            manager,
            ranked[2],
            InspectionPlan(owner_user_id=collector_id, planned_date=date.today()),
        )
        inspections.record(
            db,
            manager,
            ranked[2],
            old.id,
            InspectionUpdate(status="resolved", outcome_note="Patched."),
        )
        inspections.reopen(
            db,
            manager,
            ranked[2],
            old.id,
            InspectionReopen(
                reason="Patch failed after rain.",
                owner_user_id=collector_id,
                planned_date=soon,
            ),
        )
    demo.say("project 1: inspections planned, resolved with a photo, and reopened")

    session_factory = get_session_factory()

    def build_now(report_id: uuid.UUID) -> None:
        with session_factory() as worker_db:
            reports.build(worker_db, report_id)

    made = {}
    for fmt, unreviewed in (("csv", False), ("geojson", False), ("pdf", True)):
        made[fmt] = reports.request_report(
            db,
            manager,
            ReportRequest(format=fmt, filters=ReportFilters(), include_unreviewed=unreviewed),
            build_now,
        )
    db.expire_all()
    reports.share(db, manager, made["csv"], True)
    demo.say("project 1: CSV, GeoJSON and PDF reports (the CSV is shared with viewers)")

    # Project 2: a little review, so it differs from project 1.
    second = demo.review(
        project_ids[1],
        [("verify", {"severity_key": "medium"}), ("reject", {"reason": "Not damage."})],
    )
    demo.say(f"project 2: {len(second)} reviewed, the rest waiting for review")
    demo.say("project 3: everything waiting for review (shows the review queue)")

    how = (
        "unchanged: see backend\\sample-users-password.txt"
        if demo.reused_users
        else "the one you typed"
    )
    print(f"\nDone. Sign in at http://localhost:5173 with any of these (password: {how}):")
    for key, (name, org_role, project_roles) in PEOPLE.items():
        roles = ", ".join(project_roles) or org_role
        print(f"  {key + '@' + EMAIL_DOMAIN:<28} {name:<24} {roles}")
    return demo.reused_users


def add_county_projects(db: Session, admin_email: str, road_risk: bool = True, photos: Any = None) -> int:
    """Add one sample project per county (SAMPLE-004 ...) to the administrator's organization, next to the first three.
    The sample users must already exist (they are reused). Counties that already have their project are skipped,
    so it is safe to run again. With road_risk, road-risk forecasting is switched on for every sample project
    (the set-up then runs in the background worker, like when the switch is used in the app)."""
    if db.scalar(select(User.id).where(User.email.like(f"%@{EMAIL_DOMAIN}"))) is None:
        raise CommandError("The sample users do not exist yet. Build the first sample projects first (scripts\\demo-switch-areas.bat).")
    demo = Demo(db, secrets.token_urlsafe(24), admin_email)
    demo.create_people()
    if photos is not None:
        from app.demo_history import photo_files  # imported here: demo_history imports this module

        demo.photo_files = photo_files(photos)
        demo.say(f"using the {len(demo.photo_files)} road photos in {photos} (each one varied a little)")
    renamed = 0
    for old in db.scalars(
        select(Project).where(
            Project.organization_id == demo.org.id,
            Project.partner_reference.like(LEGACY_SAMPLE_PREFIX + "%"),
            Project.deleted_at.is_(None),
        )
    ):
        old_number = int(old.partner_reference.rsplit("-", 1)[1])
        old.partner_reference = reference(old_number)
        for new_name, old_name in OLD_NAMES.items():
            if old.name == old_name:
                old.name = new_name
        renamed += 1
    if renamed:
        db.commit()
        demo.say(f"{renamed} earlier sample project(s) renamed to the professional names and references")
    existing = set(
        db.scalars(
            select(Project.partner_reference).where(
                Project.organization_id == demo.org.id,
                Project.partner_reference.like(PARTNER_PREFIX + "%"),
                Project.deleted_at.is_(None),
            )
        )
    )
    if not any(ref.endswith(("001", "002", "003")) for ref in existing):
        raise CommandError("The first three sample projects are missing; build them first (scripts\\demo-switch-areas.bat).")
    added = 0
    print("Adding the county sample projects:")
    for number, area in enumerate(COUNTY_PROJECTS, start=len(PROJECTS) + 1):
        if reference(number) in existing:
            demo.say(f"'{area.name}' already exists, skipped")
            continue
        project_id = demo.create_project(number, area)
        demo.upload_photos(number, project_id, area)
        demo.analyse(project_id)
        demo.say(f"project '{area.name}': 5 photos uploaded and analysed")
        added += 1
    if road_risk:
        from app.core import queue
        from app.services import road_risk as road_risk_service

        print("Switching road risk on for every sample project:")
        projects_on = list(
            db.scalars(
                select(Project).where(
                    Project.organization_id == demo.org.id,
                    Project.partner_reference.like(PARTNER_PREFIX + "%"),
                    Project.deleted_at.is_(None),
                ).order_by(Project.partner_reference)
            )
        )
        for project in projects_on:
            road_risk_service.set_enabled(db, demo.ctx("admin", project.id), True, queue.send_forecast_setup)
            db.commit()
            demo.say(f"road risk on: '{project.name}' (set-up runs in the background)")
    return added


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m app.demo_data", description=__doc__.split("\n")[0]
    )
    parser.add_argument("--admin-email", help="add the sample projects to this administrator's own organization")
    parser.add_argument("--ask-password", action="store_true", help="type the password of the sample users instead of having one created")
    parser.add_argument(
        "--remove-old-sample",
        action="store_true",
        help="delete the earlier sample sets (San Francisco 'SF-...' and the first 'DEMO - ...') from the --admin-email organization, then stop",
    )
    parser.add_argument(
        "--remove-new-sample",
        action="store_true",
        help="delete the current sample projects (SAMPLE-...) from the --admin-email organization, then stop (to start over after a failed build)",
    )
    parser.add_argument(
        "--add-county-projects",
        action="store_true",
        help="add one sample project for Kane County and each of the 10 other Illinois counties (needs --admin-email), then stop",
    )
    parser.add_argument("--photos", type=Path, help="with --add-county-projects: folder of road photos (jpg/png) to use instead of drawn pictures")
    parser.add_argument("--no-road-risk", action="store_true", help="with --add-county-projects: do not switch road risk on")
    args = parser.parse_args(argv)
    try:
        if args.add_county_projects:
            if not args.admin_email:
                raise CommandError("Add --admin-email <the administrator's email> so I know which organization to use.")
            with get_session_factory()() as db:
                added = add_county_projects(db, args.admin_email, road_risk=not args.no_road_risk, photos=args.photos)
            print(f"Done. {added} county project(s) added.")
            return 0
        if args.remove_new_sample:
            if not args.admin_email:
                raise CommandError("Add --admin-email <the administrator's email> so I know which organization to clean.")
            print("Removing the current sample projects:")
            with get_session_factory()() as db:
                removed = remove_sample_projects(db, args.admin_email, ((PARTNER_PREFIX, ""),))
            print(f"Done. {removed} project(s) removed.")
            return 0
        if args.remove_old_sample:
            if not args.admin_email:
                raise CommandError("Add --admin-email <the administrator's email> so I know which organization to clean.")
            print("Removing the old sample projects:")
            with get_session_factory()() as db:
                removed = remove_sample_projects(db, args.admin_email)
            print(f"Done. {removed} project(s) removed.")
            return 0
        password = _ask_password(args.ask_password)
        with get_session_factory()() as db:
            reused = build(db, password, args.admin_email)
        if reused:
            print("  The sample users already existed, so their password is unchanged (sample-users-password.txt still applies).")
        elif not args.ask_password and not os.environ.get("DEMO_PASSWORD"):
            _save_password(password)
    except CommandError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
