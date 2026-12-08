"""The demo history script spreads photos, suggestions and reviews over past days, and only fills missing days."""

import datetime as dt

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import demo_history
from app.cli import CommandError
from app.demo_data import build
from app.models import Finding, Image
from app.models.base import utc_now

PASSWORD = "demo-password-123"


def test_history_needs_the_demo_organization_first(db: Session) -> None:
    with pytest.raises(CommandError, match="demo_data"):
        demo_history.build_history(db, days=3)


def test_history_fills_each_day_once_and_restores_the_clock(db: Session) -> None:
    build(db, PASSWORD)
    first = demo_history.build_history(db, days=3)
    assert first["days"] >= 3 and first["photos"] > 0

    days = {created.date() for created in db.scalars(select(Image.created_at).where(Image.original_filename.like("daily-survey-%")))}
    assert len(days) >= 3  # records carry their own day, not all "today"
    assert max(days) <= dt.datetime.now(dt.UTC).date()
    reviewed = {when.date() for when in db.scalars(select(Finding.reviewed_at).where(Finding.reviewed_at.is_not(None)))}
    assert len(reviewed) >= 2
    assert "verified" in set(db.scalars(select(Finding.review_status)))

    again = demo_history.build_history(db, days=3)
    assert again["photos"] == 0 and again["days"] == 0  # nothing duplicated

    import app.services.findings as findings_service

    assert findings_service.utc_now is utc_now  # the real clock is back


def test_history_can_start_from_a_given_day(db: Session) -> None:
    build(db, PASSWORD)
    start = dt.date.today() - dt.timedelta(days=2)
    result = demo_history.build_history(db, since=start)
    days = {created.date() for created in db.scalars(select(Image.created_at).where(Image.original_filename.like("daily-survey-%")))}
    assert min(days) == start and result["days"] >= 2


def test_supplied_photos_become_different_files_with_position_and_day(tmp_path) -> None:
    import io

    from PIL import Image as PILImage

    source = tmp_path / "road.jpg"
    PILImage.new("RGB", (800, 600), (90, 90, 95)).save(source)
    assert demo_history.photo_files(None) == [] and demo_history.photo_files(tmp_path) == [source]
    day = dt.date(2026, 11, 5)
    one = demo_history.real_photo(source, 1, (37.76, -122.42), day)
    two = demo_history.real_photo(source, 2, (37.76, -122.42), day)
    assert one != two  # the same source photo never gives the same file twice
    exif = PILImage.open(io.BytesIO(one)).getexif()
    assert exif.get_ifd(0x8825)[1] == "N" and "2026:11:05" in exif.get_ifd(0x8769)[0x9003]
    empty = tmp_path / "empty"
    empty.mkdir()
    with pytest.raises(CommandError, match="No .jpg"):
        demo_history.photo_files(empty)
