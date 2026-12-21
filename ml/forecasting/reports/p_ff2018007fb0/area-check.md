# Area check: Winnebago County Roadway Assessment - Rockford Downtown

Result: **Level 1 only** (risk factors; no tested forecast yet: pothole history missing or too short, so no tested percentage).

- Map zone for measuring meters: EPSG:26916; box: {'min_lon': -89.105, 'min_lat': 42.263, 'max_lon': -89.085, 'max_lat': 42.28}; area inside the boundary: 0.6 km²
- Roads (OpenStreetMap extract 2026-12-16T17:31:28Z): 532 sections, 51.0 km before roads outside the boundary are removed at load.

## Data available

| Layer | Available |
|---|---|
| pothole history (Level 2) | no (shown as missing) |
| weather (freeze-thaw, rain, snow) | yes |
| elevation (USGS, national) | yes |
| flood zones (FEMA, national) | yes |
| soil (USDA, national) | yes |
| traffic counts | yes |
| bus routes | no (shown as missing) |

## Weather stations

- USW00094822 Rockford Gtr Rockford Ap
- USC00470696 Beloit
- Snow from: USW00094822

Rule D3: within 30 km of the area's box, at least 90% of days with temperature and with rain, 2016-01-01 to 2025-12-31. 2 candidates found; the nearest 2 were measured:

| Station | Name | Distance (km) | Temperature days | Rain days | Snow days | Chosen |
|---|---|---|---|---|---|---|
| USW00094822 | Rockford Gtr Rockford Ap | 7.8 | 100% | 100% | 100% | yes |
| USC00470696 | Beloit | 25.3 | 98% | 100% | 92% | yes |
