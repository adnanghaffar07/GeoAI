"""Bus routes from a GTFS feed (a zip from the transit agency), as GeoJSON lines.

The output has the same shape the Chicago bus-route file has after download (one line per route shape, with a `route`
and a `name` property), so `static.load_static` counts the routes along each road section the same way.
Only the standard GTFS files routes.txt, trips.txt and shapes.txt are read. Plain Python, no network, no database.
"""

from __future__ import annotations

import csv
import io
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any


def read_table(archive: zipfile.ZipFile, name: str) -> list[dict[str, str]]:
    with archive.open(name) as handle:
        return list(csv.DictReader(io.TextIOWrapper(handle, encoding="utf-8-sig")))


def gtfs_routes_geojson(zip_path: Path) -> dict[str, Any]:
    """One GeoJSON line per (route, shape). Raises ValueError (with a plain message) when the feed lacks a needed file."""
    with zipfile.ZipFile(zip_path) as archive:
        missing = [n for n in ("routes.txt", "trips.txt", "shapes.txt") if n not in archive.namelist()]
        if missing:
            raise ValueError(f"The GTFS feed has no {', '.join(missing)} (routes need shapes to be drawn on the map).")
        routes = {r["route_id"]: r for r in read_table(archive, "routes.txt")}
        shape_routes: dict[str, set[str]] = defaultdict(set)
        for trip in read_table(archive, "trips.txt"):
            if trip.get("shape_id") and trip.get("route_id") in routes:
                shape_routes[trip["shape_id"]].add(trip["route_id"])
        points: dict[str, list[tuple[int, float, float]]] = defaultdict(list)
        for row in read_table(archive, "shapes.txt"):
            if row["shape_id"] in shape_routes:
                try:
                    points[row["shape_id"]].append((int(float(row["shape_pt_sequence"])), float(row["shape_pt_lon"]), float(row["shape_pt_lat"])))
                except (KeyError, ValueError):
                    continue  # a bad point is skipped, the rest of the shape is kept
    features = []
    for shape_id, pts in sorted(points.items()):
        coords = [[lon, lat] for _seq, lon, lat in sorted(pts)]
        if len(coords) < 2:
            continue
        for route_id in sorted(shape_routes[shape_id]):
            route = routes[route_id]
            label = (route.get("route_short_name") or "").strip() or route_id
            name = (route.get("route_long_name") or "").strip() or label
            features.append(
                {
                    "type": "Feature",
                    "properties": {"route": label, "name": name, "shape_id": shape_id},
                    "geometry": {"type": "LineString", "coordinates": coords},
                }
            )
    return {"type": "FeatureCollection", "features": features}
