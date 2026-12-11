# More free datasets: round 2 (research, 2026-12-10)

**Why.** The first round (`more-datasets-research.md`, 2026-11-27) covered the Illinois counties and Naperville. The Arkansas round (`arkansas-data-research-plan.md`) found no free dated pothole history there. This round looks wider: other cities with open pothole history, new road-damage photo sets for the photo AI, and one new Arkansas lead.

**How.** Web searches and page reads on 2026-12-10. Nothing was downloaded or run. Items marked **not confirmed** were not opened. No records requests and no SeeClickFix workarounds were considered (standing decisions).

## 1. Short answer

| # | Find | Use | Licence | Status |
|---|---|---|---|---|
| 1 | **Memphis 311** (ArcGIS service, request type "Street Maintenance - Potholes", with reported dates) | Nearest big city to Arkansas with dated pothole history. A transfer test here would show whether the model works in a Mid-South climate | City terms: "subject to City policies"; open licence **not confirmed** | Earlier check (round 4) counted 19,316 pothole requests with dates. Needs a licence check and a laptop test |
| 2 | **Road Damage Dataset: Potholes, Cracks, Manholes** (Italy, 2,009 photos, 1,261 potholes, 2,519 cracks, 957 manholes; YOLO and COCO files) | Independent check set for the photo AI, plus a manhole class | **CC BY 4.0** (Zenodo 10.5281/zenodo.17834373) | Confirmed from the paper |
| 3 | **San Diego "Get It Done" pothole requests** (CSV, 60.7 MB, updated daily, lat/lng, request and close dates, from 2017) | Another labelled-by-reports city. Mild climate with no freeze-thaw, so a poor match for the Chicago model | ODC-PDDL (public domain dedication); site terms page not read | Confirmed from the page |
| 4 | **Washington DC 311** (yearly datasets, CSV/GeoJSON, updated daily) | Another city with open 311 | **CC BY 4.0** | Pothole request code **not confirmed** |
| 5 | **Kansas City (Open Data KC) 311 potholes**; **Louisville 311** (yearly files) | Mid-South / Midwest candidates | **not confirmed** | Datasets exist; fields and licence not read |
| 6 | **ARDOT traffic counts via the ARDOT portal** | Arkansas traffic as a Level 1 factor | **not confirmed** | See section 4 |

## 2. Cities with open pothole history

- **Memphis (best fit for Arkansas).** The city runs 311 map services with the request type "Street Maintenance - Potholes" and a reported date. Memphis filled 82,149 potholes in 2024, so the volume is large. The service pages say usage is subject to the City's policies, so the licence needs reading before any use. Why it matters: Arkansas cities have no pothole history, but Memphis has a similar climate. Honest limit: a pass there would support, not prove, a labelled estimate for Little Rock. Little Rock would still have no tested percentage of its own.
- **San Diego.** Public-domain dedication, simple CSV. Weather is too different from Chicago for a transfer test to mean much.
- **Washington DC.** CC BY 4.0, open 311. Pothole code and history length not confirmed.
- **Kansas City and Louisville.** Open 311 data exists (Kansas City's pothole map is on Open Data KC, and its new 311 system started in March 2021, so the history there is short; Louisville has yearly files). Licences and potholes fields not confirmed.
- **Not usable:** Tulsa (a news outlet got only 34 of about 1,000 pothole requests for 2025, through records requests). Nashville: no open feed confirmed.
- Already in the national plan: New York, Boston, Philadelphia.

## 3. Photo datasets for the photo AI

Rule kept from before: never train on a set whose licence or source forbids it (the RDD2022 US part was excluded because it is Google Street View).

| Dataset | What | Licence | Verdict |
|---|---|---|---|
| Road Damage Dataset: Potholes, Cracks, Manholes (Italy, 2026) | 2,009 photos (GoPro and phone), boxes for pothole, crack, manhole | CC BY 4.0 | **Best new candidate.** Use as an outside test set (not for tuning), and for a manhole class if wanted |
| RoadDamageVision (China and Spain, drones) | 7,647 labelled damages, same D00/D10/D20/D40 codes plus Repair and Block Crack | CC BY 4.0 (page gives no fuller wording) | Drone view differs from phone photos; same concern as the RDD2022 drone part |
| Roboflow "Gopher_AI" | 460 photos, five classes | CC BY 4.0 as listed; some photos self-collected | Small, source unclear; low value |
| Bangladesh multi-class set (2026) and a 3-class classification set (1,530 photos) | Cropped or whole-photo classes, no detection boxes | not checked | Not suited to the box-based model |
| StreetSurfaceVis (Germany, Mapillary) | 9,122 street photos labelled by surface type and quality | not checked | Surface quality, not damage boxes; maybe a Level 1 idea |
| SVRDD (8,000 Baidu Street View photos) | Street-view photos | Baidu Maps content | **Excluded**: same kind of problem as the Google US subset |

The real gap is unchanged: no labelled photo set from **US roads** with a clear licence. The long-term answer stays the partner's own photos (PI-04).

## 4. Arkansas: new lead on traffic counts

The Arkansas GIS Office retired several ARDOT datasets in March 2025, including Average Daily Traffic Count (line), and says they remain downloadable through web map applications on ARDOT's portal (gis.ardot.gov). **Not tested**: the page could not be opened from this session. A read-only check from the laptop would show whether the portal has an open traffic layer, its fields and its terms. HPMS (already loaded) covers traffic on main roads only, so this would add local state-road counts.

## 5. Not worth doing

- Tulsa records requests (decided against; tiny yield anyway).
- Memphis or any city's data as a replacement for Arkansas history (it is a different city).
- Baidu or Google street-view photo sets.

## 6. Proposed next steps

| Step | Who | Size |
|---|---|---|
| Read Memphis open-data terms and count pothole requests by year (read-only laptop check) | Claude writes it, you run it | Small |
| Read ARDOT portal for an open traffic layer (read-only laptop check) | Claude writes it, you run it | Small |
| Download the Italy road-damage set and use it only as an outside test of the photo AI | Claude and you | Medium |
| Check DC 311 pothole code and history length | Claude (web) | Small |

## 6a. Results of the laptop checks (2026-12-10, `scripts\dataset-check-round2.bat` and `round3.bat`)

These replace the "not confirmed" marks above where they differ.

**Naperville (biggest find).** The City of Naperville's own pavement data is public on ArcGIS Online (service owner org `rXJ6QApc2sOtl1Pd`; description "Roads planned to be resurfaced by the City of Naperville, IL"). About 2,600 to 2,860 street segments per layer, with: PCI and PCI date, **year last surfaced (`LastSurf`)**, next surface date, patching area, crack percentages, and treatments (microsurfacing, slurry, mill, seal, in-house, reconstruction). Layers: `2027_Resurfacing_Roads`, `2026WindshieldSurvey`, `Pavement23`, `PavementPlanner2025`, `WindshieldSurveys2017` (this one also has a `DPWPothole` field). Several survey years exist, so "years since resurfaced" can be rebuilt as of past dates. No licence or copyright text is stated, so treat as research use until the city confirms. This is the "years since resurfaced" input that HPMS was too thin to give (12% filled).

**Memphis.** Only the public 311 layer answers (the other three Memphis layers asked for a token: a block, not worked around). 434,539 requests in all; pothole types: "PW (SM)-Potholes" 19,494, "PW (SM)-Pot Hole in Alley" 105, "COMM-Pot Holes" 85. Use the first only. Per year: 2023 (from 16 Oct) 454, 2024 6,763, 2025 6,690, 2026 5,777. Each row has a point location and a reported date; almost all are Closed. No licence stated.

**Kansas City** (Public Domain). Old system 2007 to March 2021: 52,443 pothole requests (2018: 3,864; 2019: 19,160; 2020: 9,753), with coordinates. New system "311 Call Center Reported Issues" (`d4px-6rwg`): 24,253 pothole rows, 2024: 8,550, 2025: 9,709, 2026: 5,993, with latitude and longitude. The years from April 2021 to 2023 are missing from these two datasets (round 4 looks for them). The 2019 and 2020 peaks match the winters (city page: about 8,700 reports by 20 April 2019; pothole state of emergency on 28 February 2020).

**Washington DC** (CC BY 4.0). The request type is a clean "Pothole" (field `SERVICECODEDESCRIPTION`), with latitude and longitude. Pothole rows per year: 2017: 6,947; 2019: 14,119; 2020: 3,902; 2021: 3,409; 2023: 2,891; 2024: 3,267; 2025: 4,360; 2026: 5,685. Layers for 2018 and 2022 were not queried.

**Louisville.** Yearly layers 2011 to 2026. There is no pothole request type: potholes sit inside the broad service name "Streets" (12,738 rows in 2024), so they can only be found by words in the description (5,602 in 2024, 3,958 in 2023). Noisy; lowest priority.

**ARDOT (Arkansas).** `Average_Daily_Traffic_Points` is public on `gis.ardot.gov/referenced`: 986 stations in the Little Rock box and 263 in the Fayetteville box, with yearly counts from 1986 and truck percent. No licence stated. The public service list (107 services) also shows **pavement condition and history layers** (Maintenance_PAV: PPCI_100ft_2024, Partial_PCI_2024_100ft, PavementHistory_2024, Pavement_Condition_2024 to 2026, ConditionHistory; Maintenance_AM: PCI) and `SIR_TIS/ADTLinear`. They are listed but their contents are not tested yet (round 4). They would cover state highways only. Several ARDOT folders (Maintenance, Materials, Hydraulics, State_Aid and others) need a token: a block, not worked around.

**IDOT Annual Highway Improvement Program.** Open service with planned state projects near Naperville (for example IL 59 and US 34 overlays). Planned work only, no licence stated.

**Not found.** Nashville, Oklahoma City, Tulsa and the Memphis Socrata check gave nothing. Kane and DuPage searches found no pavement data.

**What goes into the prediction model, in order**
1. Naperville pavement layers: new Level 1 factors (PCI, years since resurfaced), then test them as a model input on Naperville (the only area with 3.8 years and 556 requests).
2. New cities for locked transfer tests of the Chicago model, each tested once: Washington DC (clean type, CC BY 4.0), Kansas City (Public Domain, freeze-thaw climate), Memphis (nearest to Arkansas, licence to confirm). A pass supports a labelled estimate only for that city; it does not give Arkansas a tested percentage.
3. Arkansas Level 1: ARDOT traffic counts now, ARDOT pavement layers after round 4.

## 7. Sources

- Memphis 311 service layer: https://maps.memphistn.gov/mapping/rest/services/OPM/COM_311_REQUESTS_OPM/MapServer/0
- Memphis 311 request map: https://311.memphistn.gov/server/rest/services/311/311_Request_Map_PROD/FeatureServer/0
- Memphis 2024 pothole count: https://memphistn.gov/potholes-repairs-winter-weather
- San Diego pothole requests: https://data.sandiego.gov/datasets/gid-pothole/
- DC 311 2026: https://catalog.data.gov/dataset/311-city-service-requests-in-2026
- Kansas City pothole page: https://kcmo.gov/i-want-to/report-a-pothole
- Tulsa records story: https://tulsaflyer.org/2026/08/04/government/post/how-potholes-are-repaired/
- Italy road-damage paper (Scientific Reports): https://air.uniud.it/retrieve/9fca80e6-ae72-4485-8413-c8b99b696557/s41598-026-46679-4.pdf (data: https://doi.org/10.5281/zenodo.17834373)
- RoadDamageVision: https://data.mendeley.com/datasets/ypm4h4z25c
- Gopher_AI on IEEE DataPort: https://ieee-dataport.org/documents/five-class-road-damage-dataset
- StreetSurfaceVis: https://arxiv.org/pdf/2407.21454v3.pdf
- SVRDD: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11035563/
- Arkansas retired datasets notice: https://gis.arkansas.gov/2025/03/11/deprecatedretired-datasets/
