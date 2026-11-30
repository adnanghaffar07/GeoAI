# Area check: City of Little Rock

Result: **Level 1 only** (risk factors; no tested forecast yet: pothole history missing or too short, so no tested percentage).

- Map zone for measuring meters: EPSG:26915; box: {'min_lon': -92.5266, 'min_lat': 34.6207, 'max_lon': -92.1457, 'max_lat': 34.8268}; area inside the boundary: 318.7 km²
- Roads (OpenStreetMap extract 2026-11-30T14:48:49Z): 23,453 sections, 2,061.2 km before roads outside the boundary are removed at load.

## Data available

| Layer | Available |
|---|---|
| pothole history (Level 2) | no (shown as missing) |
| weather (freeze-thaw, rain, snow) | yes |
| elevation (USGS, national) | yes |
| flood zones (FEMA, national) | yes |
| soil (USDA, national) | yes |
| traffic counts | no (shown as missing) |
| bus routes | no (shown as missing) |

## Weather stations

- USW00013963 Little Rock Ap Adams Fld
- USW00003952 Little Rock
- USC00030582 Benton
- Snow from: USW00013963

Rule D3: within 30 km of the area's box, at least 90% of days with temperature and with rain, 2016-01-01 to 2025-12-31. 7 candidates found; the nearest 7 were measured:

| Station | Name | Distance (km) | Temperature days | Rain days | Snow days | Chosen |
|---|---|---|---|---|---|---|
| USW00013963 | Little Rock Ap Adams Fld | 0.0 | 100% | 100% | 100% | yes |
| USW00003952 | Little Rock | 1.1 | 100% | 100% | 100% | yes |
| USC00030582 | Benton | 8.9 | 97% | 98% | 100% | yes |
| USW00003930 | Little Rock Afb | 10.0 | 97% | 98% | 90% |  |
| USC00033862 | Keo | 14.1 | 80% | 80% | 82% |  |
| USC00031102 | Cabot | 18.8 | 80% | 81% | 97% |  |
| USC00030130 | Alum Fk | 28.8 | 97% | 97% | 100% |  |
