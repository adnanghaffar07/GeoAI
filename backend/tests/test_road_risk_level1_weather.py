"""Level 1: weather is the same for every road, so it must not set a road's level."""

from types import SimpleNamespace

from app.services import road_risk


def row(factor, level, kind="risk"):
    return SimpleNamespace(factor=factor, value=1.0, level=level, kind=kind)


def test_level1_weather_factor_is_background():
    assert road_risk._factor_out(row("freeze_thaw_14d", "medium"), level1=True).kind == "background"
    assert road_risk._factor_out(row("snow_mm_30d", "high"), level1=True).kind == "background"


def test_level1_road_factor_stays_a_risk_factor():
    assert road_risk._factor_out(row("iri", "high"), level1=True).kind == "risk"


def test_level2_keeps_weather_as_risk_factor():
    assert road_risk._factor_out(row("freeze_thaw_14d", "medium"), level1=False).kind == "risk"


def test_every_road_is_not_medium_because_of_weather():
    town_wide = road_risk._factor_out(row("freeze_thaw_14d", "medium"), level1=True)
    quiet = road_risk._factor_out(row("iri", "low"), level1=True)
    assert road_risk._top_factor_level([town_wide, quiet]) == "low"
    rough = road_risk._factor_out(row("iri", "high"), level1=True)
    assert road_risk._top_factor_level([town_wide, rough]) == "high"
