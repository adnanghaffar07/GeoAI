# Area check: St. Clair County Residential Road Survey - Downtown Belleville

Result: **Level 1 only** (risk factors; no tested forecast yet: pothole history missing or too short, so no tested percentage).

- Map zone for measuring meters: EPSG:26916; box: {'min_lon': -89.995, 'min_lat': 38.512, 'max_lon': -89.975, 'max_lat': 38.529}; area inside the boundary: 0.7 km²
- Roads (OpenStreetMap extract 2026-12-16T17:23:19Z): 604 sections, 55.4 km before roads outside the boundary are removed at load.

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

- USW00003960 Cahokia St Louis Dwtn Ap
- Snow from: USW00003960

Rule D3: within 30 km of the area's box, at least 90% of days with temperature and with rain, 2016-01-01 to 2025-12-31. 2 candidates found; the nearest 2 were measured:

| Station | Name | Distance (km) | Temperature days | Rain days | Snow days | Chosen |
|---|---|---|---|---|---|---|
| USW00013802 | Belleville Siu Rsch | 11.2 | 97% | 82% | 53% |  |
| USW00003960 | Cahokia St Louis Dwtn Ap | 13.9 | 100% | 98% | 89% | yes |
