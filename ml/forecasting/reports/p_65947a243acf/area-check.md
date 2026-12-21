# Area check: Kane County Pavement Condition Survey - Elgin Core Streets

Result: **Level 1 only** (risk factors; no tested forecast yet: pothole history missing or too short, so no tested percentage).

- Map zone for measuring meters: EPSG:26916; box: {'min_lon': -88.293, 'min_lat': 42.027, 'max_lon': -88.273, 'max_lat': 42.044}; area inside the boundary: 0.6 km²
- Roads (OpenStreetMap extract 2026-12-16T17:43:35Z): 660 sections, 59.8 km before roads outside the boundary are removed at load.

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

- USC00112736 Elgin Water
- USC00110442 Barrington 3Sw
- USW00094892 Chicago W Chicago Dupage Ap
- Snow from: USC00112736

Rule D3: within 30 km of the area's box, at least 90% of days with temperature and with rain, 2016-01-01 to 2025-12-31. 8 candidates found; the nearest 8 were measured:

| Station | Name | Distance (km) | Temperature days | Rain days | Snow days | Chosen |
|---|---|---|---|---|---|---|
| USC00112736 | Elgin Water | 2.1 | 98% | 100% | 98% | yes |
| USC00110442 | Barrington 3Sw | 12.0 | 98% | 99% | 81% | yes |
| USW00094892 | Chicago W Chicago Dupage Ap | 14.6 | 100% | 100% | 6% | yes |
| USC00112048 | Crystal Lake 4Nw | 25.6 | 82% | 82% | 86% |  |
| USC00110338 | Aurora Water | 27.5 | 100% | 100% | 89% |  |
| USC00115097 | Lisle - Morton Arboretum | 29.0 | 97% | 98% | 99% |  |
| USW00094846 | Chicago Ohare Intl Ap | 29.2 | 100% | 100% | 100% |  |
| USC00115493 | Mchenry Stratton Lock/Dam | 29.6 | 99% | 96% | 98% |  |
