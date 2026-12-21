# Area check: Fayetteville Downtown Roadway Inspection Program

Result: **Level 1 only** (risk factors; no tested forecast yet: pothole history missing or too short, so no tested percentage).

- Map zone for measuring meters: EPSG:26915; box: {'min_lon': -94.167, 'min_lat': 36.054, 'max_lon': -94.147, 'max_lat': 36.072}; area inside the boundary: 0.8 km²
- Roads (OpenStreetMap extract 2026-12-16T17:03:03Z): 651 sections, 56.1 km before roads outside the boundary are removed at load.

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

- USW00093993 Fayetteville Drake Fld
- USC00037963 Winslow 7Ne
- USW00053922 Fayetteville Springdale Nw Ar
- Snow from: USW00093993

Rule D3: within 30 km of the area's box, at least 90% of days with temperature and with rain, 2016-01-01 to 2025-12-31. 4 candidates found; the nearest 4 were measured:

| Station | Name | Distance (km) | Temperature days | Rain days | Snow days | Chosen |
|---|---|---|---|---|---|---|
| USC00032444 | Fayetteville Exp Stn | 3.3 | 75% | 75% | 4% |  |
| USW00093993 | Fayetteville Drake Fld | 4.9 | 100% | 100% | 100% | yes |
| USC00037963 | Winslow 7Ne | 24.9 | 96% | 96% | 9% | yes |
| USW00053922 | Fayetteville Springdale Nw Ar | 27.5 | 99% | 100% | 92% | yes |
