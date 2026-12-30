[Tiếng Việt](README.md) | [English](README.en.md)

# OpenStreetMap Map Ops & QA/QC — Xuan La – Vo Chi Cong – Ngoai Giao Doan, Hanoi

A hands-on project demonstrating end-to-end **OpenStreetMap (OSM)** editing, routing attribute standardization, and quality assurance (QA/QC) using **JOSM**, **Mapillary**, **Esri World Imagery**, and **OSMCha**. The study area covers the Vo Chi Cong – Xuan La intersection and Ngoai Giao Doan Urban Area (Hanoi, Vietnam).

- **OSM Contributor:** [LeVanBen_GIS](https://www.openstreetmap.org/user/LeVanBen_GIS)
- **Date:** December 30, 2026
- **Total Scope:** 3 changesets | 3 created | 40 modified | 0 deleted

## 1. Verified Changeset Log

| # | Changeset | Links | Technical Scope | Created / Modified / Deleted |
| :-: | :--- | :--- | :--- | :---: |
| 1 | `#194016818` | [OSM](https://www.openstreetmap.org/changeset/194016818) · [OSMCha](https://osmcha.org/changesets/194016818) | Fixed dangling road topology nodes and cleaned up invalid/redundant tags around Vo Chi Cong – Xuan La. | 0 / 10 / 0 |
| 2 | `#194021263` | [OSM](https://www.openstreetmap.org/changeset/194021263) · [OSMCha](https://osmcha.org/changesets/194021263) | Standardized `lanes`, `surface`, and `oneway` tags on completed road axes in Ngoai Giao Doan. | 0 / 20 / 0 |
| 3 | `#194032968` | [OSM](https://www.openstreetmap.org/changeset/194032968) · [OSMCha](https://osmcha.org/changesets/194032968) | Added missing `no_left_turn` restrictions (except buses and two-wheelers) on both directions of the `primary` outer lanes, removed a conflicting `motorcar=no` tag, split the right-turn diverge node, and fixed `turn:lanes`. | 3 / 10 / 0 |
<p align="center"><img src="osmcha_changesets.png" alt="OSMCha Summary" width="420"></p>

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

## 4. Tools & Data Sources

- **Editing & QA:** JOSM (*Lane and road attributes* paint style), JOSM Validator, OSMCha.
- **Reference Imagery:** Mapillary street-level imagery, Esri World Imagery, local field knowledge.
