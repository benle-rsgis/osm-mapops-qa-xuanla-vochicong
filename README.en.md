[Tiếng Việt](README.md) | [English](README.en.md)

# OpenStreetMap Map Ops & QA/QC — Xuan La – Vo Chi Cong – Ngoai Giao Doan, Hanoi

A hands-on project demonstrating end-to-end **OpenStreetMap (OSM)** editing, routing attribute standardization, and automated quality assurance (QA/QC) using **JOSM**, **Mapillary**, **Esri World Imagery**, **OSMCha**, **Python (Overpass/GeoPandas)**, **PostGIS**, and **QGIS**. The study area covers the Vo Chi Cong – Xuan La – Nguyen Hoang Ton corridor and Ngoai Giao Doan Urban Area (Hanoi, Vietnam).

- **OSM Contributor:** [LeVanBen_GIS](https://www.openstreetmap.org/user/LeVanBen_GIS)
- **Date:** December 30–31, 2026
- **Total Scope:** 4 changesets | 5 created | 44 modified | 0 deleted
> **Phase 2 — Engine-Level Validation:** To see how these OSM edits and turn restrictions behave inside a live routing & map-matching engine (Dockerized Valhalla + Meili HMM), check out the companion repository: [`valhalla-routing-mapmatch-hanoi`](https://github.com/benle-rsgis/valhalla-routing-mapmatch-hanoi).

## 1. Verified Changeset Log

| # | Changeset | Links | Technical Scope | Created / Modified / Deleted |
| :-: | :--- | :--- | :--- | :---: |
| 1 | `#194016818` | [OSM](https://www.openstreetmap.org/changeset/194016818) · [OSMCha](https://osmcha.org/changesets/194016818) | Fixed dangling road topology nodes and cleaned up invalid/redundant tags around Vo Chi Cong – Xuan La. | 0 / 10 / 0 |
| 2 | `#194021263` | [OSM](https://www.openstreetmap.org/changeset/194021263) · [OSMCha](https://osmcha.org/changesets/194021263) | Standardized `lanes`, `surface`, and `oneway` tags on completed road axes in Ngoai Giao Doan. | 0 / 20 / 0 |
| 3 | `#194032968` | [OSM](https://www.openstreetmap.org/changeset/194032968) · [OSMCha](https://osmcha.org/changesets/194032968) | Added missing `no_left_turn` restrictions (except buses and two-wheelers) on both directions of the `primary` outer lanes, removed a conflicting `motorcar=no` tag, split the right-turn diverge node, and fixed `turn:lanes`. | 3 / 10 / 0 |
| 4 | `#194063759` | [OSM](https://www.openstreetmap.org/changeset/194063759) · [OSMCha](https://osmcha.org/changesets/194063759) | Fixed misplaced `lanes=5` on `way/980632900` and `trunk_link`, resolved `motorcar=no` / `maxspeed:motorcar=60` conflict, added `turn:lanes` on the `trunk` branch, and added 2 missing `no_left_turn` relations (except buses and two-wheelers) at Vo Chi Cong – Nguyen Hoang Ton. | 2 / 4 / 0 |

<p align="center">
  <img src="images/osmcha_changesets.png" alt="Summary of 4 verified changesets on OSMCha" width="420">
</p>

## 2. Three-Layer QA/QC Workflow

1. **Geometry & Topology:**
   - Modeled the dual-carriageway cross-section of Vo Chi Cong Boulevard by distinguishing the central car-only lanes (`highway=trunk`), parallel mixed-traffic frontage roads (`highway=primary`), and crossover connectors (`highway=trunk_link`).
   - Connected dangling nodes and ran **JOSM Validator** prior to upload to confirm zero `Errors` and preserve existing bus routes and `Ring Road 2` relations.
2. **Routing Attributes:**
   - Added consistent `lanes`, `oneway`, and `surface` tags on completed road axes (separating `lanes=3` on car carriageways and `lanes=2` on mixed-traffic frontage roads).
   - Identified and removed a semantic conflict on the southbound `primary` approach (`17.78 m` segment), where `motorcar=no` coexisted with `maxspeed:motorcar=60`, inadvertently blocking through-moving cars in routing engines.
3. **Turn Restrictions & Lane Guidance:**
   - Resolved a dual-branch routing leak on both approaches (northbound toward Nhat Tan Bridge and southbound toward Buoi): the parallel `trunk_link` already carried `no_left_turn`, while the adjacent `primary` carriageway lacked any restriction.
   - Created `type=restriction` (`from` – `via` – `to`) relations with `restriction=no_left_turn` and `except=bicycle;motorcycle;bus;mofa;moped` on both directions.
   - Split the approach way at the right-turn slip-road diverge node to isolate `turn:lanes=left;through|right` strictly upstream of the turn, removing erroneous `|right` values downstream and inside the intersection box.

## 3. Field Reference Mapping (QCVN 41:2024/BGTVT to OSM)

Cross-checked against Vietnam's national road signage regulation **QCVN 41:2024/BGTVT** (issued under Circular 51/2024/TT-BGTVT, effective January 1, 2025), verified via Mapillary street-level imagery and field observation:

| Field Observation | OSM Tags / Relation | Rationale |
| :--- | :--- | :--- |
| Sign **P.123a** (*No Left Turn*) with car supplementary plate and exemption for buses/two-wheelers | `type=restriction`<br>`restriction=no_left_turn`<br>`except=bicycle;motorcycle;bus;mofa;moped` | Restricts cars from turning left while allowing buses, motorcycles, mopeds, and bicycles; avoids using `motorcar=no`, which wrongly blocks straight movement. |
| **Marking 4.4** (yellow box-junction crosshatch indicating no stopping) paired with directional arrows upstream of the right-turn split (right-turn right lane; left+through left lane) | `lanes=2`<br>`turn:lanes=left;through\|right` | Captures exact lane movement upstream of the slip-road split; way split prevents invalid `\|right` guidance downstream of the diverge. |
| Segments downstream of the right-turn split or inside the intersection without new lane arrows | Keep `lanes=2`, omit `turn:lanes` | Follows OSM's on-the-ground rule and avoids conflicting lane guidance prompts in routing engines. |

## 4. Automated QA/QC Pipeline & Vo Chi Cong – Nguyen Hoang Ton Expansion

Alongside manual editing in JOSM, this repository includes an automated Python ETL & QA pipeline (`scripts/qa_overpass.py`), equivalent PostGIS spatial QA rules (`scripts/postgis_qa_rules.sql`), and QGIS visualization covering the bounding box `(21.058, 105.792, 21.073, 105.812)` (Vo Chi Cong – Xuan La – Nguyen Hoang Ton – Ngoai Giao Doan).

### Changeset #4 — Vo Chi Cong – Nguyen Hoang Ton Audit
- **Changeset:** [`#194063759`](https://www.openstreetmap.org/changeset/194063759) (`+2` created, `4` modified, `0` deleted)
- **Field-verified fixes (southbound toward Buoi):**
  - Corrected misplaced `lanes=5` and 6-slot `turn:lanes` on the 2-lane mixed carriageway (`way/980632900`) and connecting `trunk_link` left over from an earlier revert (`#192499500`).
  - Resolved the `motorcar=no` vs. `maxspeed:motorcar=60` conflict on `way/1448367792` (`highway=primary`) to reflect current rules allowing cars straight through the mixed lanes.
  - Added `turn:lanes=left|left;through|through|through` on the 4-lane southbound `trunk` carriageway.
  - Added 2 missing `type=restriction` (`restriction=no_left_turn`, `except=bicycle;motorcycle;mofa;moped;bus`) relations across both parallel branches (`primary` and `trunk`) to close dual-branch routing leaks.

### Before → After QA Metrics & Rule Tuning (False-Positive Reduction)

| QA Metric | Baseline Run | After Changeset `#194063759` | After Rule Tuning (`construction`) |
| :--- | :---: | :---: | :---: |
| Active roads fetched (`trunk`–`service`) | 943 | 943 | 943 |
| Turn restrictions fetched | 18 | **20** | **20** |
| `high`: `TURN_LANES_COUNT_MISMATCH` | 1 | **0** | **0** |
| `high`: `ACCESS_SPEED_CONFLICT` | 1 | **0** | **0** |
| `warning`: `DANGLING_ENDPOINT` | 2 | 2 | **0** |
| `medium`: `MISSING_CORE_TAGS` | 98 | 98 | 98 |
| **Total QA issues** | **102** | **100** | **98** |

- **False-Positive Reduction (`DANGLING_ENDPOINT`):** Initial runs flagged 2 `tertiary` endpoints (`way/1576520487`, `way/1576520614`). Manual review confirmed both connect directly to `highway=construction` ways (`way/1458379484`, `way/1507497574`). Rather than tagging invalid `noexit=yes` on OSM, `scripts/qa_overpass.py` was tuned to fetch `construction`/`proposed` ways strictly as connectivity context (`CONTEXT_HIGHWAYS`), dropping false positives (`warning: 2 → 0`) while keeping active road counts and tag-completeness checks intact.

### QGIS Spatial QA Visualization

![QGIS QA Overview](images/qgis_qa_overview.png)
*Legend: **Blue lines** = 943 active road segments in bbox; **Red diamonds** = 20 validated turn restriction relations along Vo Chi Cong and nearby junctions; **Orange points** = 98 remaining `medium` (`MISSING_CORE_TAGS`) backlog items (0 `high`, 0 `warning`).*

## 5. Data Sources & Tools

- **Manual Editing & Validation:** JOSM (Map Paint Style: *Lane and road attributes*), JOSM Validator, OSMCha.
- **Automated QA/QC & Visualization:** Python 3 (`Overpass API`, `GeoPandas`, `Shapely`, `Pandas`), PostGIS SQL (`scripts/postgis_qa_rules.sql`), QGIS (`GeoPackage`).
- **Field References:** Mapillary street-level imagery, Esri World Imagery, and on-site surveys across Vo Chi Cong – Xuan La, Vo Chi Cong – Nguyen Hoang Ton, and Ngoai Giao Doan.
- 
---

## Tác giả

**Lê Văn Bền (Ben Le)** — GIS & Map Operations / OSM QA/QC<br>
GitHub: [@benle-rsgis](https://github.com/benle-rsgis) | OSM: [`LeVanBen_GIS`](https://www.openstreetmap.org/user/LeVanBen_GIS) | Email: `benle.rsgis@gmail.com`
