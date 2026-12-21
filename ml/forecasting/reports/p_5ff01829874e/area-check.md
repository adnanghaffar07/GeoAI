# Area check: Peoria County Street Condition Survey - Downtown Peoria

Result: **Level 1 only** (risk factors; no tested forecast yet: pothole history missing or too short, so no tested percentage).

- Map zone for measuring meters: EPSG:26916; box: {'min_lon': -89.6, 'min_lat': 40.685, 'max_lon': -89.58, 'max_lat': 40.702}; area inside the boundary: 0.7 km²
- Roads (OpenStreetMap extract 2026-12-16T17:17:07Z): 633 sections, 50.7 km before roads outside the boundary are removed at load.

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

- USW00014842 General Wayne A Downing Intl A
- USC00111836 Congerville 2Nw
- Snow from: USW00014842

Rule D3: within 30 km of the area's box, at least 90% of days with temperature and with rain, 2016-01-01 to 2025-12-31. 2 candidates found; the nearest 2 were measured:

| Station | Name | Distance (km) | Temperature days | Rain days | Snow days | Chosen |
|---|---|---|---|---|---|---|
| USW00014842 | General Wayne A Downing Intl A | 7.4 | 100% | 100% | 100% | yes |
| USC00111836 | Congerville 2Nw | 29.4 | 99% | 99% | 93% | yes |
