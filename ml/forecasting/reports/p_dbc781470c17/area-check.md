# Area check: Champaign County Street Assessment - Downtown Champaign

Result: **Level 1 only** (risk factors; no tested forecast yet: pothole history missing or too short, so no tested percentage).

- Map zone for measuring meters: EPSG:26916; box: {'min_lon': -88.254, 'min_lat': 40.108, 'max_lon': -88.234, 'max_lat': 40.125}; area inside the boundary: 0.7 km²
- Roads (OpenStreetMap extract 2026-12-16T17:21:18Z): 722 sections, 60.7 km before roads outside the boundary are removed at load.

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

- USC00118740 Champaign 3S
- USW00094870 Champaign Urbana Willard Ap
- USW00054808 Champaign 9 Sw
- Snow from: USC00118740

Rule D3: within 30 km of the area's box, at least 90% of days with temperature and with rain, 2016-01-01 to 2025-12-31. 4 candidates found; the nearest 4 were measured:

| Station | Name | Distance (km) | Temperature days | Rain days | Snow days | Chosen |
|---|---|---|---|---|---|---|
| USC00118740 | Champaign 3S | 2.6 | 99% | 100% | 100% | yes |
| USW00094870 | Champaign Urbana Willard Ap | 8.6 | 100% | 99% | 1% | yes |
| USW00054808 | Champaign 9 Sw | 11.8 | 100% | 95% | 0% | yes |
| USC00116344 | Ogden | 23.6 | 100% | 100% | 100% |  |
