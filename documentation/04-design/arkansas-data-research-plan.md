# Arkansas data research plan (Fayetteville, Little Rock and nearby areas)

Date: 2026-11-30
Status: plan only. Nothing here is tested yet. All tests are read-only checks run by the user on the laptop (the cloud shell cannot reach most of these sites).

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
