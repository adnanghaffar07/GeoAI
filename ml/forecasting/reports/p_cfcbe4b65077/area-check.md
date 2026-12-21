# Area check: McLean County Roadway Condition Survey - Downtown Bloomington

Result: **Level 1 only** (risk factors; no tested forecast yet: pothole history missing or too short, so no tested percentage).

- Map zone for measuring meters: EPSG:26916; box: {'min_lon': -89.005, 'min_lat': 40.476, 'max_lon': -88.985, 'max_lat': 40.493}; area inside the boundary: 0.7 km²
- Roads (OpenStreetMap extract 2026-12-16T17:32:33Z): 649 sections, 59.3 km before roads outside the boundary are removed at load.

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

- USW00054831 Bloomington Normal Ap
- USC00116200 Normal 4Ne
- USC00111836 Congerville 2Nw
- Snow from: USC00116200

Rule D3: within 30 km of the area's box, at least 90% of days with temperature and with rain, 2016-01-01 to 2025-12-31. 3 candidates found; the nearest 3 were measured:

| Station | Name | Distance (km) | Temperature days | Rain days | Snow days | Chosen |
|---|---|---|---|---|---|---|
| USW00054831 | Bloomington Normal Ap | 3.0 | 99% | 97% | 1% | yes |
| USC00116200 | Normal 4Ne | 6.9 | 98% | 99% | 100% | yes |
| USC00111836 | Congerville 2Nw | 24.5 | 99% | 99% | 93% | yes |
