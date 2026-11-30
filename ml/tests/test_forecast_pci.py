"""A city's pavement condition score (PCI) as background information (no network, no database)."""

from forecasting.risk_factors import INFORMATION_ONLY, level_of
from forecasting.static import pci_rows

CFG = {"pci_field": "MD_PRE_PCI", "year_field": "YEAR"}
LINE = {"type": "LineString", "coordinates": [[0, 0], [1, 1]]}


def test_low_pci_is_the_risky_end():
    assert [level_of("pavement_pci", v, {}) for v in (10, 39.9, 40, 70, 70.1, 95)] == ["high", "high", "medium", "medium", "low", "low"]
    assert level_of("pavement_pci", None, {}) == "missing"


def test_pci_is_always_information_only():
    assert "pavement_pci" in INFORMATION_ONLY


def test_pci_rows_skip_bad_scores_and_pieces_without_a_shape():
    data = {
        "features": [
            {"properties": {"MD_PRE_PCI": 53.2, "YEAR": 2026}, "geometry": LINE},
            {"properties": {"MD_PRE_PCI": 120, "YEAR": 2026}, "geometry": LINE},  # outside 0-100: skipped, never corrected
            {"properties": {"MD_PRE_PCI": None}, "geometry": LINE},  # no score
            {"properties": {"MD_PRE_PCI": 80}, "geometry": None},  # no shape
            {"properties": {"MD_PRE_PCI": 0}, "geometry": LINE},  # 0 is a real score (failed pavement)
        ]
    }
    rows, skipped = pci_rows(data, CFG)
    assert [(r[0], r[1]) for r in rows] == [(53.2, 2026), (0.0, None)]
    assert skipped == 3
