# Area check: Kankakee County Roadway Inspection - Downtown Kankakee

Result: **Level 1 only** (risk factors; no tested forecast yet: pothole history missing or too short, so no tested percentage).

- Map zone for measuring meters: EPSG:26916; box: {'min_lon': -87.872, 'min_lat': 41.1115, 'max_lon': -87.852, 'max_lat': 41.1285}; area inside the boundary: 0.7 km²
- Roads (OpenStreetMap extract 2026-12-16T17:28:25Z): 709 sections, 62.6 km before roads outside the boundary are removed at load.

## Data available

| Layer | Available |
|---|---|
| pothole history (Level 2) | no (shown as missing) |
| weather (freeze-thaw, rain, snow) | no (shown as missing) |
| elevation (USGS, national) | yes |
| flood zones (FEMA, national) | yes |
| soil (USDA, national) | yes |
| traffic counts | yes |
| bus routes | no (shown as missing) |

## Weather stations

- **None passed the rule**: weather factors are shown as missing.
- Snow from: no station with a snow record

Rule D3: within 30 km of the area's box, at least 90% of days with temperature and with rain, 2016-01-01 to 2025-12-31. 1 candidates found; the nearest 1 were measured:

| Station | Name | Distance (km) | Temperature days | Rain days | Snow days | Chosen |
|---|---|---|---|---|---|---|
| USC00114603 | Kankakee Wwtp | 1.3 | 98% | 84% | 83% |  |
