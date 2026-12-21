# Area check: Rock Island County Street Condition Survey - Downtown Rock Island

Result: **Level 1 only** (risk factors; no tested forecast yet: pothole history missing or too short, so no tested percentage).

- Map zone for measuring meters: EPSG:26915; box: {'min_lon': -90.59, 'min_lat': 41.501, 'max_lon': -90.57, 'max_lat': 41.518}; area inside the boundary: 0.6 km²
- Roads (OpenStreetMap extract 2026-12-16T17:26:23Z): 452 sections, 43.3 km before roads outside the boundary are removed at load.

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

- USC00117391 Rock Is L&D 15
- USW00014923 Moline Quad City Intl Ap
- USC00132070 Davenport Wfo
- Snow from: USW00014923

Rule D3: within 30 km of the area's box, at least 90% of days with temperature and with rain, 2016-01-01 to 2025-12-31. 5 candidates found; the nearest 5 were measured:

| Station | Name | Distance (km) | Temperature days | Rain days | Snow days | Chosen |
|---|---|---|---|---|---|---|
| USC00117391 | Rock Is L&D 15 | 0.4 | 95% | 100% | 99% | yes |
| USW00014923 | Moline Quad City Intl Ap | 7.0 | 100% | 100% | 100% | yes |
| USC00132070 | Davenport Wfo | 10.4 | 100% | 100% | 100% | yes |
| USW00094982 | Davenport | 10.4 | 100% | 100% | 97% |  |
| USC00134705 | Le Claire L&D 14 | 15.4 | 99% | 98% | 0% |  |
