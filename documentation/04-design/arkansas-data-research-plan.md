# Arkansas data research plan (Fayetteville, Little Rock and nearby areas)

Date: 2026-11-30 (updated 2026-12-02)
Status: tests run in ten read-only rounds on the laptop (rounds 1-2 on 2026-11-30, rounds 3-10 afterwards), plus two weather checks. Results are in the sections below. Conclusion: no free, dated pothole or street-request history found for any Arkansas area, so Arkansas stays Level 1. The plan text after the results sections is the original plan.

## Results (2026-11-30)

Scripts: `ml/forecasting/arkansas_research_check.py` (round 1) and `arkansas_research_check2.py` (round 2), run with `scripts\arkansas-research-check.bat` and `...check2.bat`.

| Test | Result |
|---|---|
| 1 Little Rock 311 | Not found. data.littlerock.gov now redirects to littlerock.gov "City of LR Data". It lists only business licenses, IT maintenance/uptime, permits 2019-2026, rental registry, unsafe/vacant properties. No 311 or street data. Only route left: records request (deferred by the user). |
| 2 Fayetteville | Server is maps.fayetteville-ar.gov/server/rest/services. Request layers are sidewalk only (11 open, 106 closed), no street/pothole requests. Useful: Engineering/Pavement_Management layer 25 "Current PCI" (2,454 segments, year 2026) and Current_PCI layer 0 (20,908 segments, PCI, surface, class, rehab type, 2021-2026). Street layer (EAM_Transportation layer 6, 13,066 rows) has owner (MAINTOWNER), surface, function class, lanes, snow route. `Transportation/Transportation_EDIT` and folders Communications, Library, Parking need a token: a block, not worked around. |
| 3 Rogers / Bentonville / Lowell | gis.rogersar.gov and maps.rogersar.gov have only street classes (200 rows) and utility layers publicly. No request or work-order layer; other folders need a token. Nothing for Bentonville or Lowell. ORT route layer has 1 route (54) and 119 stops: use the GTFS feed instead. |
| 4 Conway | streets/Potholes layer 0 "Current [2022] Potholes": 2,670 points, fields only distress type and uid, no dates (one survey, not history). streets/Streets (11,709 rows, road class, design, surface). streets/PMI: PCI 2016 (1,291 rows) plus map layers 2017-2025. |
| 5 GTFS | Mobility Database catalog lists 6 Arkansas feeds. Active with routes + shapes: Ozark Regional Transit (https://passio3.com/ozark/passioTransit/gtfs/google_transit.zip), City of Fort Smith. Rock Region Metro: current feed not found (rrmetro.org/gtfs.zip is 404; the catalog's other copy is deprecated). Also JET (Jonesboro) and Eureka Springs, both inactive in the catalog. |
| 6 Arkansas centerlines (ACF layer 18) | Little Rock box 26,382 rows (Little Rock, North Little Rock, Sherwood, Maumelle, Jacksonville). rd_surftyp: Paved 18,808, Unpaved 5,365. rd_class gives owner type: Municipal 13,817, Private 4,498, County 2,969, State 2,533, Federal 285. |
| 7 FHWA MyStreet Arkansas_Urban layer 1 | Traffic bands AADT_LVL (<9000, 9000-15000, >15000), speed band, lane band. Little Rock box 5,406 rows; Fayetteville box 2,396 rows. Bands are coarser than our busy_bands (5000, 15000, 30000). Licence not checked. |

Decisions from the results
- Level 2 (percentage) is not possible for any Arkansas area now: no dated street-request history found.
- Level 1 can be strengthened with: Fayetteville PCI layers, ACF road class/surface/owner type, Ozark Regional Transit GTFS, FHWA traffic bands (after a licence check), Conway potholes (2022 snapshot) and PCI.
- Little Rock 311 can only come from a records request. Draft only if the user asks.

Next steps
1. Build loaders for the Level 1 additions above (new code).
2. Find the current Rock Region Metro GTFS feed by hand on rrmetro.org.
3. Check the FHWA MyStreet layer licence and source before using it.

## Rounds 3-10: hunt for dated request history (read-only)

Scripts: `ml/forecasting/arkansas_research_check3.py` to `arkansas_research_check10.py`, run with `scripts\arkansas-research-check3.bat` to `...check10.bat`. Logs: `backend\arkansas_research_check3.log` to `...check10.log` (git-ignored). Nothing was worked around: a token, 403 or timeout is recorded as a block. The round numbers here are script rounds, separate from test numbers 1-7 above.

| Round | What was tried | Result |
|---|---|---|
| 3 | Archives of the old Little Rock 311 dataset (Wayback); bentonville311.com; Open311 (GeoReport v2) endpoints for Little Rock, Fayetteville, Bentonville, Fort Smith and SeeClickFix; a nearby city with open history (Memphis) | Bentonville 311 is a website only (no open-data page, no Open311). Open311: Little Rock timed out, Fayetteville and Bentonville 404, Fort Smith 403, SeeClickFix 400. Memphis (Tennessee, not Arkansas) has an open 311 layer of about 430,000 requests, so open 311 data exists in the region, but not for Arkansas areas. |
| 4 | Springdale ArcGIS server (gis1.springdalear.gov); Memphis potholes and dates | Springdale server root answered HTTP 500. Memphis has 19,316 pothole requests with dates (neighbour cross-check only; not used). |
| 5-6 | Download and inspect the archived Little Rock 311 file; peek at the other archived dataset files | The archive holds only a 100-row sample of the old dataset (ticket fields, issue types, status, dates, address, location). Other dataset files returned 404 or have no archived metadata. A listing of names matching request/311/street gave nothing. |
| 7-8 | List archived pages of data.littlerock.gov; capture the raw 311 dataset file and its relatives | No saved copy of the full dataset file was found in the archive. |
| 9 | Live Socrata endpoint for the portal; archived sample | The live endpoint answers HTTP 404. Only the 100-row archived sample exists. |
| 10 | Citizen Connect front page; Little Rock ArcGIS server folders; common data addresses on the site (read-only GETs) | Citizen Connect page and the common data addresses do not exist (404). The Little Rock GIS server lists planning, permits, base maps and aerial layers only, with no street or request layer. The Utilities folder needs a token (a block, not worked around). |

Conclusion from rounds 1-10
- No free, dated street-request history was found for Little Rock, Fayetteville or the neighbouring cities. Level 2 (a tested percentage) is not possible for any Arkansas area now.
- The only remaining route is a records request to the Little Rock 311 office. The user decided not to send one, so Arkansas stays Level 1.
- Level 1 is strengthened with the layers named in the earlier decisions (Fayetteville PCI, state centerline class/surface/owner, bus routes, traffic bands after a licence check).

## Weather findings and the Level 1 weather fix (2026-12-01)

Checks: `ml/forecasting/weather_freshness_check.py` and `openmeteo_check.py` (logs `backend\weather-freshness-check.log`, `backend\openmeteo-check.log`).

- NOAA GHCN-Daily has no data after 2026-11-22 for the airport stations and 2026-11-25 for the other areas, including Chicago. The Winslow station stopped on 2026-09-15. This is why the Road risk page said "up to Nov 23" and did not change after Update now.
- Weather is the same for every road in an area, and the old Level 1 rule counted weather as a risk factor, which raised almost every road to at least Medium (High 243, Medium 9,073, Low 0 in Fayetteville). Weather barely changes day to day, so the counts did not move either.
- Open-Meteo (free, no key, CC BY 4.0, non-commercial) matches station weather closely. For Chicago over 22 overlap days: highs bias -0.1 C, lows bias -0.5 C, 21 of 22 freezing nights agree. At Drake Field (Fayetteville) the lows run about 2.2 C too warm, so estimates are labelled as estimates.

Changes (committed 2026-12-01; tests passed: forecasting 96, backend 341, frontend 150)
- `ml/forecasting/live.py`: after a station's last day, fill missing days up to yesterday with Open-Meteo, only for Level 1 areas, at most 90 days, silent if Open-Meteo is unreachable. Estimated days are replaced by real station data when NOAA catches up (the next refresh reloads the station rows).
- `backend/app/services/road_risk.py`: for Level 1 areas, weather factors count as background facts and no longer set a road's level. A road's level now comes from road-specific factors (for example road roughness or pavement score). Level 2 areas are unchanged.
- Screens: the Recent weather panel shows the real last weather day, a note on estimated days, and a warning when data is more than 3 days old. The Level 1 notice explains the new rule.
- Checked by the user on 2026-12-01: the Fayetteville fix works.

Open items
- Optional NWS station observations as a second fallback if Open-Meteo is unreachable.
- Little Rock project set-up check; county test project.

## Original plan (before testing)

## Goal

Arkansas is Level 1 today (risk factors, no percentage). To reach Level 2 (a tested percentage) we need pothole or street-repair request history. This plan finds out what exists, for the two cities and the cities around them, and in what order to test it.

## Areas

| Group | Main city | Nearby cities to include |
|---|---|---|
| Northwest Arkansas | Fayetteville | Springdale, Rogers, Bentonville, Lowell, Johnson, Farmington, Cave Springs, Centerton, Bella Vista |
| Central Arkansas | Little Rock | North Little Rock, Sherwood, Maumelle, Jacksonville, Conway, Benton, Bryant |
| Extra (later) | none | Fort Smith, Jonesboro, Hot Springs |

## What we know so far (from searches, not yet tested)

Little Rock
- 311 runs on a Motorola Solutions system. Pothole requests go through it.
- An older Open Knowledge survey lists "311 Service Requests 2016-Year to Date" on data.littlerock.gov as bulk, openly licensed data. It is old, so first check the portal is still live and has a street/pothole type.
- Terms of the Citizens Connect app say requests are public records (Arkansas FOIA).

Fayetteville and Northwest Arkansas
- Fayetteville: "Work Request Polyline" and "Sidewalk Maintenance Requests" layers on maps.fayetteville-ar.gov (not yet queried).
- Rogers GIS server (gis.rogersar.gov) covers Rogers, Bentonville, Lowell, Cave Springs, Centerton, Highfill, Little Flock, Pea Ridge. It has street classes, roads, contours, and Ozark Regional Transit (ORT) routes and stops.
- Springdale has a GIS page and an issue reporter. No open request data seen.
- NWA Regional Planning Commission (nwarpc.org) hosts interactive maps for about 20 cities.

Central Arkansas
- Conway publishes GIS data and web maps (data.conwayarkansas.gov, api.conwayarkansas.gov/gis). Also Civic Access Portal and police Calls for Service.
- North Little Rock, Sherwood, Maumelle, Jacksonville, Benton, Bryant: no open request data found yet. Sherwood uses Citizen Request Tracker (no public data seen).

Other
- Fort Smith Click and Fix is the city's request app (SeeClickFix-style; earlier test was a 403 block, not worked around).
- Jonesboro uses Request Tracker (no public data seen).
- ARDOT takes pothole reports through Ask ARDOT. A newspaper quote says ARDOT has no statewide pothole list.
- Arkansas GIS Office removed several ARDOT datasets. ADT is gone and the ARDOT pavement layer needs a token (both tested; not usable).
- FHWA geo.dot.gov has "MyStreet/Arkansas_Urban" urban centerlines (not yet tested).

## Plan: tests in priority order

Each test is read-only: list the service, count rows, print 2 sample rows, log to `backend\<name>.log`. A token or 403 is recorded as a block and is not worked around.

| # | Test | Group | Why | Pass means |
|---|---|---|---|---|
| 1 | data.littlerock.gov 311 dataset: is it live, how many rows, which request types, dates, lat/lon | Little Rock | The only likely source of pothole history | Pothole rows with date and location, 2+ years |
| 2 | Fayetteville Work Request Polyline + Sidewalk layers: fields, types, date range, pothole/street counts | Fayetteville | Possible repair history | Street/pothole type with dates |
| 3 | Rogers GIS service list: any request/work-order layer; ORT routes and stops | Rogers, Bentonville, Lowell | Nearby cities' history and bus routes | Request layer found, or routes/stops only |
| 4 | Conway ArcGIS services: street, work-order, request layers | Conway | Central Arkansas neighbour | Any request or street-maintenance layer |
| 5 | GTFS feeds: Rock Region Metro (Little Rock area), Ozark Regional Transit / Razorback Transit (NWA) | Both groups | Bus routes feature (needs new reader code, Chicago-only today) | Feed downloads and has routes + shapes |
| 6 | Arkansas Centerlines (GIS Office layer 18) fields for owner and surface type, in a Little Rock box | Little Rock | Road owner and surface as risk factors | Owner or surface field filled |
| 7 | FHWA MyStreet Arkansas_Urban centerlines fields | Both | Alternative to test 6 | Usable fields |
| 8 | Fort Smith Click and Fix, Jonesboro, Hot Springs, Sherwood, North Little Rock: look for any open page/API | Extras | Only after 1-7 | Open feed, no token |

## Decisions that depend on results

- Test 1 passes: build Little Rock 311 pothole history, then run the locked Chicago transfer test once (Level 2 path). Needs a loader for this portal's format.
- Test 1 fails but test 2 or 3 passes: same path for that city only; check enough history first (Level 2 needs a long enough record).
- Nothing passes: Arkansas stays Level 1. Records requests (Arkansas FOIA) are the remaining route. User deferred these for now, so ask again only then.
- Tests 5-7 add Level 1 risk factors (bus routes, owner, surface) and do not give a percentage.

## Licence and rules notes

- SeeClickFix data: non-commercial licence (CC BY-NC-SA 3.0 US). Blocked anyway.
- Token Required or 403: record as a block. Do not work around.
- Keep the pipeline User-Agent and contact email on every request.
- Nothing from tests is added to `sources.yaml` or area files until it passes.

## Deliverables

- One script set: `ml/forecasting/arkansas_research_check.py` plus `.ps1` and `.bat` (same pattern as `ardot_data_check`), covering tests 1-7.
- A short result note added to `arkansas-level1-test.md` (only when the user says to).
- New area files for Springdale, Rogers, Bentonville, Conway, North Little Rock only if the user wants them as separate Level 1 areas.

## Sources used for this plan

- https://us-cities.survey.okfn.org/entry/littlerock/service-requests.html
- https://www.littlerock.gov/city-administration/city-departments/information-technology/cyber-security/citizens-connect-mobile-apps-terms-of-service
- https://gis.rogersar.gov/gis/rest/services/Base_Layers/MapServer/legend
- https://www.nwarpc.org/interactive-gis-maps/
- https://api.conwayarkansas.gov/gis
- https://data.conwayarkansas.gov/arcgis/rest/services/webmaps/CityPlansWorks/MapServer
- https://geo.dot.gov/server/rest/services/MyStreet/Arkansas_Urban/MapServer
- https://www.fortsmithar.gov/resident-resources/report-an-issue/fort-smith-click-fix
- https://www.sherwoodar.gov/RequestTracker.aspx
- https://www.jonesboroar.gov/RequestTracker.aspx
- https://www.pressreader.com/usa/northwest-arkansas-democrat-gazette/20210307/282037624905520
