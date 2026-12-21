# Area check: DeKalb County Pavement Assessment - Downtown DeKalb

Result: **Level 1 only** (risk factors; no tested forecast yet: pothole history missing or too short, so no tested percentage).

- Map zone for measuring meters: EPSG:26916; box: {'min_lon': -88.761, 'min_lat': 41.921, 'max_lon': -88.741, 'max_lat': 41.938}; area inside the boundary: 0.6 km²
- Roads (OpenStreetMap extract 2026-12-16T17:41:36Z): 591 sections, 55.9 km before roads outside the boundary are removed at load.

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

- USC00112223 De Kalb
- USW00054811 Shabbona 5 Nne
- USW00004808 Chicago Aurora Muni Ap
- Snow from: USC00112223

Rule D3: within 30 km of the area's box, at least 90% of days with temperature and with rain, 2016-01-01 to 2025-12-31. 3 candidates found; the nearest 3 were measured:

| Station | Name | Distance (km) | Temperature days | Rain days | Snow days | Chosen |
|---|---|---|---|---|---|---|
| USC00112223 | De Kalb | 1.2 | 99% | 99% | 92% | yes |
| USW00054811 | Shabbona 5 Nne | 11.4 | 99% | 100% | 0% | yes |
| USW00004808 | Chicago Aurora Muni Ap | 27.2 | 100% | 99% | 6% | yes |
