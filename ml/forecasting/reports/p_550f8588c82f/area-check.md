# Area check: Little Rock Residential Street Assessment - Hillcrest

Result: **Level 1 only** (risk factors; no tested forecast yet: pothole history missing or too short, so no tested percentage).

- Map zone for measuring meters: EPSG:26915; box: {'min_lon': -92.315, 'min_lat': 34.742, 'max_lon': -92.293, 'max_lat': 34.761}; area inside the boundary: 1.1 km²
- Roads (OpenStreetMap extract 2026-12-16T17:01:06Z): 643 sections, 56.7 km before roads outside the boundary are removed at load.

## Data available

| Layer | Available |
|---|---|
| pothole history (Level 2) | no (shown as missing) |
| weather (freeze-thaw, rain, snow) | yes |
| elevation (USGS, national) | yes |
| flood zones (FEMA, national) | yes |
| soil (USDA, national) | yes |
| traffic counts | yes |
| bus routes | yes |

## Weather stations

- USW00013963 Little Rock Ap Adams Fld
- USW00003952 Little Rock
- USW00003930 Little Rock Afb
- Snow from: USW00013963

Rule D3: within 30 km of the area's box, at least 90% of days with temperature and with rain, 2016-01-01 to 2025-12-31. 3 candidates found; the nearest 3 were measured:

| Station | Name | Distance (km) | Temperature days | Rain days | Snow days | Chosen |
|---|---|---|---|---|---|---|
| USW00013963 | Little Rock Ap Adams Fld | 5.5 | 100% | 100% | 100% | yes |
| USW00003952 | Little Rock | 8.8 | 100% | 100% | 100% | yes |
| USW00003930 | Little Rock Afb | 21.7 | 97% | 98% | 90% | yes |
