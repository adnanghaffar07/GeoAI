"""Bus routes from a GTFS feed (no network, no database)."""

import zipfile

import pytest

from forecasting.gtfs import gtfs_routes_geojson


def make_feed(path, with_shapes=True):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("routes.txt", "route_id,route_short_name,route_long_name\nR1,54,Rogers Loop\nR2,,Night Line\n")
        z.writestr("trips.txt", "route_id,trip_id,shape_id\nR1,t1,S1\nR1,t2,S1\nR2,t3,S2\nR2,t4,\n")
        if with_shapes:
            z.writestr(
                "shapes.txt",
                "shape_id,shape_pt_lat,shape_pt_lon,shape_pt_sequence\n"
                "S1,36.2,-94.1,2\nS1,36.1,-94.0,1\nS2,36.3,-94.2,1\nS2,36.4,-94.3,2\nS2,bad,-94.3,3\n",
            )
    return path


def test_one_line_per_route_shape_in_point_order(tmp_path):
    data = gtfs_routes_geojson(make_feed(tmp_path / "feed.zip"))
    by_route = {f["properties"]["route"]: f for f in data["features"]}
    assert set(by_route) == {"54", "R2"}  # no short name: the route id is the label
    assert by_route["54"]["properties"]["name"] == "Rogers Loop"
    assert by_route["54"]["geometry"]["coordinates"] == [[-94.0, 36.1], [-94.1, 36.2]]  # sorted by sequence
    assert len(by_route["R2"]["geometry"]["coordinates"]) == 2  # the bad point is skipped


def test_feed_without_shapes_says_so(tmp_path):
    with pytest.raises(ValueError, match="shapes.txt"):
        gtfs_routes_geojson(make_feed(tmp_path / "feed.zip", with_shapes=False))
