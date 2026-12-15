"""The demo data script builds a full, clearly labelled DEMO organization, and only once."""

import datetime as dt

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import demo_data
from app.cli import CommandError
from app.demo_data import ORG_NAME, build
from app.models import Finding, Image, Inspection, Organization, Project, Report, User

PASSWORD = "demo-password-123"


class _FixedDate(dt.date):
    """The demo stamps photos with dates counted back from today, and the TEST DETECTOR's
    made-up results depend on the photo file, so the number of suggestions changed from day
    to day. A fixed "today" makes the test repeatable."""

    @classmethod
    def today(cls) -> "_FixedDate":
        return cls(2026, 10, 15)


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(demo_data, "date", _FixedDate)


def test_demo_data_builds_every_stage_and_runs_only_once(db: Session) -> None:
    build(db, PASSWORD)

    org = db.scalar(select(Organization).where(Organization.name == ORG_NAME))
    assert org is not None
    projects = list(db.scalars(select(Project).where(Project.organization_id == org.id)))
    assert sorted(p.name for p in projects) == sorted(a.name for a in demo_data.PROJECTS)
    assert all(p.partner_reference.startswith(demo_data.PARTNER_PREFIX) for p in projects)
    assert (
        db.scalar(select(func.count()).select_from(User).where(User.email.like("%@pavement-program.example")))
        == len(demo_data.PEOPLE)
    )
    assert db.scalar(select(func.count()).select_from(Image)) == 15
    statuses = set(db.scalars(select(Finding.review_status)))
    assert {"ai_generated", "verified", "rejected", "needs_field_check"} <= statuses
    assert (
        db.scalar(select(func.count()).select_from(Finding).where(Finding.origin == "manual")) == 1
    )
    inspection_states = set(db.scalars(select(Inspection.status)))
    assert {"planned", "resolved", "reopened"} <= inspection_states
    reports = list(db.scalars(select(Report)))
    assert sorted(r.format for r in reports) == ["csv", "geojson", "pdf"]
    assert all(r.status == "completed" for r in reports)
    assert any(r.shared_with_viewers for r in reports)

    with pytest.raises(CommandError, match="already exists"):
        build(db, PASSWORD)


def test_short_password_is_refused(db: Session) -> None:
    with pytest.raises(CommandError, match="Password"):
        build(db, "short")


def test_sample_projects_can_go_into_an_existing_administrators_organization(db: Session) -> None:
    from app.cli import create_organization

    create_organization(db, name="Code Automation", admin_email="owner@example.test", admin_name="Owner", admin_password=PASSWORD)
    own = db.scalar(select(Organization).where(Organization.name == "Code Automation"))
    assert own is not None
    with pytest.raises(CommandError, match="No account"):
        build(db, PASSWORD, admin_email="nobody@example.test")

    build(db, PASSWORD, admin_email="owner@example.test")

    assert db.scalar(select(Organization).where(Organization.name == ORG_NAME)) is None  # no second organization
    names = list(db.scalars(select(Project.name).where(Project.organization_id == own.id)))
    assert sorted(names) == sorted(a.name for a in demo_data.PROJECTS)
    with pytest.raises(CommandError, match="already exist"):
        build(db, PASSWORD, admin_email="owner@example.test")


def test_old_sample_sets_are_removed_and_the_new_one_built_with_the_same_users(
    db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The earlier sample sets (San Francisco "SF-...", first "DEMO-...") are deleted with their own command; building the
    new set again reuses the sample users (no duplicate membership, no new password), and a project of the user's own
    that merely starts with "DEMO-" is left alone."""
    admin_email = f"admin@{demo_data.EMAIL_DOMAIN}"
    new_prefix = demo_data.PARTNER_PREFIX
    assert new_prefix not in ("SF-", "DEMO-")
    monkeypatch.setattr(demo_data, "PARTNER_PREFIX", demo_data.LEGACY_PREFIX)
    assert build(db, PASSWORD) is False  # the old set: users are new
    monkeypatch.setattr(demo_data, "PARTNER_PREFIX", new_prefix)
    own = db.scalar(select(Project).limit(1))
    assert own is not None
    own.partner_reference = "DEMO-777"  # looks like the first set by reference, but its name is not "DEMO - ..."
    db.commit()

    assert demo_data.remove_sample_projects(db, admin_email) == 2
    assert demo_data.remove_sample_projects(db, admin_email) == 0  # nothing left to remove
    assert db.get(Project, own.id).deleted_at is None  # type: ignore[union-attr]

    assert build(db, PASSWORD, admin_email) is True  # users already existed
    live = list(
        db.scalars(select(Project).where(Project.deleted_at.is_(None), Project.partner_reference.like(new_prefix + "%")))
    )
    assert sorted(p.name for p in live) == sorted(a.name for a in demo_data.PROJECTS)
    assert db.scalar(select(func.count()).select_from(User).where(User.email.like("%@pavement-program.example"))) == len(
        demo_data.PEOPLE
    )


def test_remove_old_sample_needs_an_administrator(db: Session) -> None:
    with pytest.raises(CommandError, match="No account"):
        demo_data.remove_sample_projects(db, "nobody@example.com")


def test_a_removed_new_set_can_be_built_again(db: Session) -> None:
    """After a failed build the current set is removed (soft delete) and built again; removed projects do not block it."""
    admin_email = f"admin@{demo_data.EMAIL_DOMAIN}"
    build(db, PASSWORD)
    assert demo_data.remove_sample_projects(db, admin_email, ((demo_data.PARTNER_PREFIX, ""),)) == 3
    assert build(db, PASSWORD, admin_email) is True
    live = list(db.scalars(select(Project).where(Project.deleted_at.is_(None))))
    assert sorted(p.name for p in live) == sorted(a.name for a in demo_data.PROJECTS)

