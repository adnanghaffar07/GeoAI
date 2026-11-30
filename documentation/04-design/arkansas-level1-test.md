# Arkansas: Level 1 test areas (2026-11-30)

**Why.** The team lead asked for Arkansas to be included in the software for testing. This document records what data exists for Arkansas and what was built.

## 1. Result in one paragraph

Two Arkansas areas run as **Level 1** (risk factors, no percentage): **Little Rock** (`little_rock`) and **Fayetteville** (`fayetteville_ar`). No reachable pothole or 311 report data was found for Arkansas, so there is no tested percentage there. The pipeline runs unchanged outside Illinois: boundary, weather stations, elevation, flood zones, soils, roads and HPMS all come from national sources.

## 2. What was checked (`scripts\arkansas-data-check.bat`, 2026-11-30)

| Source | Finding |
|---|---|
| Little Rock open data portals (`data.littlerock.gov`, `data.littlerockar.gov`, `311data.littlerockar.gov`) | Gone: 404, domain not found, or no address. The older 311 dataset (2016 to date, public domain) is no longer reachable |
| Little Rock map server (`maps.littlerock.gov`) | No 311 or street-request layer. 86 portal items match "service request", only old templates and unrelated apps |
| Little Rock 311 system | Motorola web portal with a public search page, no data feed found |
| Fayetteville map server (`maps.fayetteville-ar.gov`) | No pothole layer. Has sidewalk requests and pavement condition: "Current PCI" 2,454 segments, "Street Rehab" 20,908 features, "Rehab Activity" 21 records (fields: PCI, rehab type, year, length) |
| SeeClickFix API v2 (Little Rock, Fort Smith, Fayetteville, Bentonville, Conway, Jonesboro) | HTTP 403 on every request, also with the pipeline's own name. Not worked around |
| State | The state transportation department keeps no statewide pothole list (newspaper report, 2021) |

Not tried: records requests (decided against for now). Fort Smith takes reports through SeeClickFix ("Fort Smith Click & Fix"), so a count there could not be checked.

## 3. What was built

- Area files `ml/forecasting/config/areas/little_rock.yaml` and `fayetteville_ar.yaml` (Level 1, boundary from OpenStreetMap, weather stations chosen by rule D3).
- Check script `ml/forecasting/arkansas_data_check.py` with `scripts\arkansas-data-check.bat/.ps1`.
- Both areas run end to end with `scripts\forecast-area.bat`.

## 4. Results

| | Little Rock | Fayetteville |
|---|---|---|
| Area inside boundary | 318.7 km² | 146.9 km² |
| Road sections (OpenStreetMap) | 23,453 (22,830 in the Level 1 report) | 9,916 (9,311 in the Level 1 report) |
| Weather stations | Little Rock Airport, Little Rock, Benton (97 to 100% complete) | Winslow 7NE, Fayetteville-Springdale NW AR, Fayetteville Drake Field |
| HPMS (FHWA map service, answered this time) | 11,775 pieces | 4,630 pieces |
| Roughness measured (sections) | 998 | 603 |
| Traffic counts | none configured (missing); HPMS traffic on about 6,100 sections | none configured (missing); HPMS traffic on about 2,800 sections |
| Bus routes | missing | missing |
| Tested forecast | no (Level 1 only) | no (Level 1 only) |

Weather on the report dates (Little Rock 2026-11-26, Fayetteville 2026-11-23): no frost or snow in either; Fayetteville shows all road sections at "medium" freeze-thaw and the "upper" heavy-rain group.

Reports: `ml/forecasting/reports/little_rock/` and `reports/fayetteville_ar/` (`area-check.md`, `level1-risk-factors.md`).

## 5. Limits

- No percentage and no tested forecast: Arkansas has no pothole history in the pipeline.
- The Level 1 factor cut-offs come from Chicago's training years. They were not checked for Arkansas.
- Traffic counts exist only as HPMS on main roads; Arkansas has no regional traffic source configured.
- The Level 1 report date is behind the run date (Little Rock 4 days, Fayetteville 7 days), because the national weather files lag and the report uses the last day all chosen stations have.

## 6. Ways to get a tested Arkansas percentage later

1. A records request to Little Rock 311 (Public Works) for pothole requests with dates and locations (not done: decided against for now).
2. Fort Smith through SeeClickFix, if its API opens again, or by asking SeeClickFix for non-commercial access (the pipeline already credits them for the Illinois towns).
3. Fayetteville's pavement condition layers as a Level 1 input ("years since rehab", PCI). Earlier work in Cook found no link between pavement scores and report risk, so expect little gain for percentages.
4. A city that publishes pothole data openly (not found among the six Arkansas cities checked).

## 7. In the application

Forecasting is per project: a project with a survey area builds its own Level 1 area from the project's boundary (area limit set by `forecast_max_area_km2`). Arkansas should therefore work in the app without a code change: create a project with a survey area in Little Rock or Fayetteville, then Settings > Road risk > switch on. **Not yet tried in the app.**
