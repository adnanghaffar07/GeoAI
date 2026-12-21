# Area check: Sangamon County Pavement Inspection - Springfield Downtown

Result: **Level 1 only** (risk factors; no tested forecast yet: pothole history missing or too short, so no tested percentage).

- Map zone for measuring meters: EPSG:26916; box: {'min_lon': -89.655, 'min_lat': 39.791, 'max_lon': -89.635, 'max_lat': 39.808}; area inside the boundary: 0.7 km²
- Roads (OpenStreetMap extract 2026-12-16T17:12:08Z): 646 sections, 54.6 km before roads outside the boundary are removed at load.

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

- USW00093822 Springfield Abraham Lincoln Ca
- USC00116765 Petersburg 1E
- Snow from: USW00093822

Rule D3: within 30 km of the area's box, at least 90% of days with temperature and with rain, 2016-01-01 to 2025-12-31. 2 candidates found; the nearest 2 were measured:

| Station | Name | Distance (km) | Temperature days | Rain days | Snow days | Chosen |
|---|---|---|---|---|---|---|
| USW00093822 | Springfield Abraham Lincoln Ca | 4.8 | 100% | 100% | 100% | yes |
| USC00116765 | Petersburg 1E | 27.8 | 97% | 99% | 84% | yes |
