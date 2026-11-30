# Area check: City of Fayetteville

Result: **Level 1 only** (risk factors; no tested forecast yet: pothole history missing or too short, so no tested percentage).

- Map zone for measuring meters: EPSG:26915; box: {'min_lon': -94.3028, 'min_lat': 35.9844, 'max_lon': -94.0217, 'max_lat': 36.1539}; area inside the boundary: 146.9 km²
- Roads (OpenStreetMap extract 2026-11-30T15:09:06Z): 9,916 sections, 857.5 km before roads outside the boundary are removed at load.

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

- USW00093993 Fayetteville Drake Fld
- USC00037963 Winslow 7Ne
- USW00053922 Fayetteville Springdale Nw Ar
- Snow from: USW00093993

Rule D3: within 30 km of the area's box, at least 90% of days with temperature and with rain, 2016-01-01 to 2025-12-31. 4 candidates found; the nearest 4 were measured:

| Station | Name | Distance (km) | Temperature days | Rain days | Snow days | Chosen |
|---|---|---|---|---|---|---|
| USC00032444 | Fayetteville Exp Stn | 0.0 | 75% | 75% | 4% |  |
| USW00093993 | Fayetteville Drake Fld | 0.0 | 100% | 100% | 100% | yes |
| USC00037963 | Winslow 7Ne | 14.4 | 96% | 96% | 9% | yes |
| USW00053922 | Fayetteville Springdale Nw Ar | 15.1 | 99% | 100% | 92% | yes |
