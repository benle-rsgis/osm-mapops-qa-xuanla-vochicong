"""
Automated OSM Map Ops QA/QC pipeline for Xuan La - Vo Chi Cong - Ngoai Giao Doan, Hanoi.
Fetches road ways, noexit nodes, and restriction relations via Overpass API,
runs 6 automated QA checks, and exports GeoPackage (QGIS / PostGIS ready) + CSV.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd
import requests
from shapely.geometry import LineString, Point

# (south, west, north, east) — covers Ngoai Giao Doan & Vo Chi Cong - Xuan La
DEFAULT_BBOX = (21.0580, 105.7920, 21.0730, 105.8120)

OVERPASS_ENDPOINTS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
)
USER_AGENT = (
    "osm-mapops-qa-xuanla-vochicong/1.0 "
    "(https://github.com/benle-rsgis/osm-mapops-qa-xuanla-vochicong)"
)

HIGHWAY_REGEX = (
    "^(trunk|trunk_link|primary|primary_link|secondary|secondary_link|"
    "tertiary|tertiary_link|residential|unclassified|service)$"
)
CONTEXT_HIGHWAYS = {"construction", "proposed"}
MAJOR_HIGHWAYS = {
    "trunk",
    "trunk_link",
    "primary",
    "primary_link",
    "secondary",
    "secondary_link",
    "tertiary",
}
VALID_EXCEPT_VALUES = {
    "bicycle",
    "motorcycle",
    "mofa",
    "moped",
    "bus",
    "psv",
    "taxi",
    "hgv",
    "goods",
    "motorcar",
    "motor_vehicle",
    "emergency",
    "foot",
    "agricultural",
    "destination",
    "delivery",
    "electric_bicycle",
}
CONFLICT_PAIRS = (
    ("motorcar", "maxspeed:motorcar"),
    ("motorcycle", "maxspeed:motorcycle"),
    ("hgv", "maxspeed:hgv"),
    ("bicycle", "maxspeed:bicycle"),
)


def build_query(bbox: tuple[float, float, float, float]) -> str:
    south, west, north, east = bbox
    return f"""[out:json][timeout:60];
way["highway"~"{HIGHWAY_REGEX}"]({south},{west},{north},{east})->.roads;
way["highway"~"^(construction|proposed)$"]({south},{west},{north},{east})->.context_ways;
(
  .roads;
  .context_ways;
  node(w.roads)["noexit"="yes"];
  relation["type"="restriction"]({south},{west},{north},{east});
);
out body geom;
"""


def fetch_overpass(query: str, max_retries: int = 3) -> dict[str, Any]:
    headers = {"User-Agent": USER_AGENT}
    last_err: Exception | None = None

    for endpoint in OVERPASS_ENDPOINTS:
        for attempt in range(1, max_retries + 1):
            try:
                print(f"[INFO] Fetching {endpoint} (attempt {attempt}/{max_retries})...")
                resp = requests.post(
                    endpoint,
                    data={"data": query},
                    headers=headers,
                    timeout=90,
                )
                if resp.status_code in (429, 502, 503, 504):
                    wait_s = 5 * attempt
                    print(f"[WARN] HTTP {resp.status_code}; waiting {wait_s}s before retry...")
                    time.sleep(wait_s)
                    continue
                resp.raise_for_status()
                payload = resp.json()
                if "remark" in payload and "runtime error" in payload["remark"].lower():
                    raise RuntimeError(f"Overpass remark: {payload['remark']}")
                return payload
            except (requests.RequestException, ValueError, RuntimeError) as exc:
                last_err = exc
                wait_s = 3 * attempt
                print(f"[WARN] Error from {endpoint}: {exc}; retrying in {wait_s}s...")
                time.sleep(wait_s)

    raise RuntimeError(f"All Overpass endpoints failed. Last error: {last_err}")


def parse_positive_int(val: str | None) -> int | None:
    if val is None:
        return None
    text = str(val).strip()
    return int(text) if text.isdigit() and int(text) > 0 else None


def make_issue(
    rule_id: str,
    severity: str,
    osm_type: str,
    osm_id: int,
    highway: str,
    name: str,
    detail: str,
    geom: Any,
) -> dict[str, Any]:
    return {
        "rule_id": rule_id,
        "severity": severity,
        "osm_type": osm_type,
        "osm_id": int(osm_id),
        "highway": highway,
        "name": name,
        "detail": detail,
        "osm_url": f"https://www.openstreetmap.org/{osm_type}/{osm_id}",
        "geometry": geom,
    }


def extract_restriction_point(members: list[dict[str, Any]]) -> Point | None:
    """Return representative point for a restriction relation (preferring 'via')."""
    for role_target in ("via", "from", "to"):
        for m in members:
            if m.get("role") != role_target:
                continue
            if m.get("type") == "node" and "lat" in m and "lon" in m:
                return Point(m["lon"], m["lat"])
            if m.get("type") == "way" and m.get("geometry"):
                coords = [(pt["lon"], pt["lat"]) for pt in m["geometry"]]
                if len(coords) >= 2:
                    return LineString(coords).interpolate(0.5, normalized=True)
                if len(coords) == 1:
                    return Point(coords[0])
    return None


def run_qa(
    payload: dict[str, Any],
    bbox: tuple[float, float, float, float],
    edge_margin: float = 0.0005,
) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame, gpd.GeoDataFrame]:
    south, west, north, east = bbox
    elements = payload.get("elements", [])

    noexit_nodes: set[int] = set()
    ways: list[dict[str, Any]] = []
    relations: list[dict[str, Any]] = []

    for el in elements:
        el_type = el.get("type")
        if el_type == "node":
            if el.get("tags", {}).get("noexit") == "yes":
                noexit_nodes.add(int(el["id"]))
        elif el_type == "way" and el.get("geometry"):
            ways.append(el)
        elif el_type == "relation":
            relations.append(el)

    node_to_ways: dict[int, set[int]] = defaultdict(set)
    road_rows: list[dict[str, Any]] = []
    issues: list[dict[str, Any]] = []

    for w in ways:
        wid = int(w["id"])
        for nid in w.get("nodes", []):
            node_to_ways[int(nid)].add(wid)

    # ---- Road parsing + Way QA rules ----
    for w in ways:
        wid = int(w["id"])
        tags = w.get("tags", {})
        if tags.get("highway") in CONTEXT_HIGHWAYS:
            continue
        coords = [(pt["lon"], pt["lat"]) for pt in w["geometry"]]
        if len(coords) < 2:
            continue
        geom = LineString(coords)
        hw = tags.get("highway", "")
        name = tags.get("name", "")
        oneway = tags.get("oneway", "")
        lanes = tags.get("lanes", "")
        surface = tags.get("surface", "")

        road_rows.append(
            {
                "osm_id": wid,
                "highway": hw,
                "name": name,
                "oneway": oneway,
                "lanes": lanes,
                "lanes_forward": tags.get("lanes:forward", ""),
                "lanes_backward": tags.get("lanes:backward", ""),
                "surface": surface,
                "maxspeed": tags.get("maxspeed", ""),
                "maxspeed_motorcar": tags.get("maxspeed:motorcar", ""),
                "maxspeed_motorcycle": tags.get("maxspeed:motorcycle", ""),
                "maxspeed_hgv": tags.get("maxspeed:hgv", ""),
                "maxspeed_bicycle": tags.get("maxspeed:bicycle", ""),
                "motorcar": tags.get("motorcar", ""),
                "motorcycle": tags.get("motorcycle", ""),
                "motor_vehicle": tags.get("motor_vehicle", ""),
                "hgv": tags.get("hgv", ""),
                "bicycle": tags.get("bicycle", ""),
                "turn_lanes": tags.get("turn:lanes", ""),
                "turn_lanes_forward": tags.get("turn:lanes:forward", ""),
                "turn_lanes_backward": tags.get("turn:lanes:backward", ""),
                "tags_json": json.dumps(tags, ensure_ascii=False),
                "geometry": geom,
            }
        )

        # Rule 1: Missing core routing tags on major roads
        if hw in MAJOR_HIGHWAYS:
            missing = [k for k in ("lanes", "oneway", "surface") if not tags.get(k)]
            if missing:
                issues.append(
                    make_issue(
                        "MISSING_CORE_TAGS",
                        "medium",
                        "way",
                        wid,
                        hw,
                        name,
                        f"Missing routing tags: {', '.join(missing)}",
                        geom.interpolate(0.5, normalized=True),
                    )
                )

        # Rule 2: Access vs. maxspeed semantic conflict (e.g., motorcar=no + maxspeed:motorcar=60)
        for access_key, speed_key in CONFLICT_PAIRS:
            if tags.get(access_key) == "no" and tags.get(speed_key):
                issues.append(
                    make_issue(
                        "ACCESS_SPEED_CONFLICT",
                        "high",
                        "way",
                        wid,
                        hw,
                        name,
                        f"Conflict: {access_key}=no with {speed_key}={tags.get(speed_key)}",
                        geom.interpolate(0.5, normalized=True),
                    )
                )

        # Rule 3: turn:lanes count vs lanes mismatch & direction check
        is_oneway = oneway in ("yes", "-1", "1", "true")
        if tags.get("turn:lanes"):
            tl_count = len(tags["turn:lanes"].split("|"))
            if is_oneway:
                lanes_int = parse_positive_int(lanes)
                if lanes_int is not None and tl_count != lanes_int:
                    issues.append(
                        make_issue(
                            "TURN_LANES_COUNT_MISMATCH",
                            "high",
                            "way",
                            wid,
                            hw,
                            name,
                            f"turn:lanes has {tl_count} slots ({tags['turn:lanes']}), but lanes={lanes_int}",
                            geom.interpolate(0.5, normalized=True),
                        )
                    )
            else:
                issues.append(
                    make_issue(
                        "TURN_LANES_DIRECTION_AMBIGUOUS",
                        "medium",
                        "way",
                        wid,
                        hw,
                        name,
                        "Non-oneway way uses turn:lanes instead of :forward/:backward",
                        geom.interpolate(0.5, normalized=True),
                    )
                )

        for side in ("forward", "backward"):
            tl_side = tags.get(f"turn:lanes:{side}")
            lanes_side = parse_positive_int(tags.get(f"lanes:{side}"))
            if tl_side and lanes_side is not None:
                tl_count = len(tl_side.split("|"))
                if tl_count != lanes_side:
                    issues.append(
                        make_issue(
                            "TURN_LANES_COUNT_MISMATCH",
                            "high",
                            "way",
                            wid,
                            hw,
                            name,
                            f"turn:lanes:{side} has {tl_count} slots ({tl_side}), but lanes:{side}={lanes_side}",
                            geom.interpolate(0.5, normalized=True),
                        )
                    )

        # Rule 4: Dangling endpoint strictly inside bbox on major roads
        nodes = w.get("nodes", [])
        if hw in MAJOR_HIGHWAYS and len(nodes) >= 2 and nodes[0] != nodes[-1]:
            endpoints = (
                ("start", int(nodes[0]), coords[0]),
                ("end", int(nodes[-1]), coords[-1]),
            )
            for end_label, nid, (lon, lat) in endpoints:
                inside_inner_bbox = (
                    (south + edge_margin) <= lat <= (north - edge_margin)
                    and (west + edge_margin) <= lon <= (east - edge_margin)
                )
                if inside_inner_bbox and nid not in noexit_nodes and len(node_to_ways[nid]) == 1:
                    issues.append(
                        make_issue(
                            "DANGLING_ENDPOINT",
                            "warning",
                            "way",
                            wid,
                            hw,
                            name,
                            f"Unconnected {end_label} node {nid} inside inner bbox (noexit!=yes)",
                            Point(lon, lat),
                        )
                    )

    # ---- Restriction relation parsing + QA rules ----
    restriction_rows: list[dict[str, Any]] = []
    for rel in relations:
        rid = int(rel["id"])
        tags = rel.get("tags", {})
        members = rel.get("members", [])

        restriction_type = tags.get("restriction", "")
        if not restriction_type:
            alt = [v for k, v in tags.items() if k.startswith("restriction:")]
            restriction_type = alt[0] if alt else ""

        except_val = tags.get("except", "")
        from_count = sum(1 for m in members if m.get("role") == "from")
        via_count = sum(1 for m in members if m.get("role") == "via")
        to_count = sum(1 for m in members if m.get("role") == "to")
        member_summary = "; ".join(
            f"{m.get('role','')}:{m.get('type','')}/{m.get('ref','')}" for m in members
        )
        pt_geom = extract_restriction_point(members)

        if pt_geom is not None:
            restriction_rows.append(
                {
                    "osm_id": rid,
                    "restriction_type": restriction_type,
                    "except_val": except_val,
                    "from_count": from_count,
                    "via_count": via_count,
                    "to_count": to_count,
                    "member_summary": member_summary,
                    "tags_json": json.dumps(tags, ensure_ascii=False),
                    "geometry": pt_geom,
                }
            )

        # Rule 5: Incomplete restriction relation
        problems = []
        if not restriction_type:
            problems.append("missing restriction tag")
        if from_count == 0:
            problems.append("missing 'from'")
        if via_count == 0:
            problems.append("missing 'via'")
        if to_count == 0:
            problems.append("missing 'to'")

        if problems:
            issues.append(
                make_issue(
                    "INVALID_RESTRICTION_RELATION",
                    "high",
                    "relation",
                    rid,
                    "restriction",
                    restriction_type or "(unnamed)",
                    "; ".join(problems),
                    pt_geom,
                )
            )

        # Rule 6: Unrecognized value in 'except' tag
        if except_val:
            tokens = [t.strip().lower() for t in except_val.split(";") if t.strip()]
            unknown = [t for t in tokens if t not in VALID_EXCEPT_VALUES]
            if unknown:
                issues.append(
                    make_issue(
                        "RESTRICTION_UNKNOWN_EXCEPT",
                        "medium",
                        "relation",
                        rid,
                        "restriction",
                        restriction_type or "(unnamed)",
                        f"Unknown except value(s): {', '.join(unknown)}",
                        pt_geom,
                    )
                )

    roads_gdf = gpd.GeoDataFrame(road_rows, crs="EPSG:4326")
    restrictions_gdf = (
        gpd.GeoDataFrame(restriction_rows, crs="EPSG:4326")
        if restriction_rows
        else gpd.GeoDataFrame(
            columns=[
                "osm_id",
                "restriction_type",
                "except_val",
                "from_count",
                "via_count",
                "to_count",
                "member_summary",
                "tags_json",
                "geometry",
            ],
            geometry="geometry",
            crs="EPSG:4326",
        )
    )
    issues_gdf = (
        gpd.GeoDataFrame(issues, crs="EPSG:4326")
        if issues
        else gpd.GeoDataFrame(
            columns=[
                "rule_id",
                "severity",
                "osm_type",
                "osm_id",
                "highway",
                "name",
                "detail",
                "osm_url",
                "geometry",
            ],
            geometry="geometry",
            crs="EPSG:4326",
        )
    )
    return roads_gdf, restrictions_gdf, issues_gdf


def main() -> int:
    parser = argparse.ArgumentParser(description="OSM Map Ops QA/QC via Overpass API")
    parser.add_argument(
        "--bbox",
        nargs=4,
        type=float,
        metavar=("SOUTH", "WEST", "NORTH", "EAST"),
        default=DEFAULT_BBOX,
        help="Bounding box in WGS84 (default: Xuan La - Vo Chi Cong - Ngoai Giao Doan)",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("outputs"),
        help="Output directory for JSON cache, GPKG, and CSV",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Reuse cached outputs/osm_raw.json instead of querying Overpass API",
    )
    args = parser.parse_args()

    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_path = out_dir / "osm_raw.json"
    gpkg_path = out_dir / "osm_data.gpkg"
    csv_path = out_dir / "qa_issues.csv"
    bbox = tuple(args.bbox)

    if args.offline:
        if not raw_path.exists():
            print(f"[ERROR] Offline mode requested but cache not found: {raw_path}", file=sys.stderr)
            return 1
        print(f"[INFO] Loading cached data from {raw_path}")
        payload = json.loads(raw_path.read_text(encoding="utf-8"))
    else:
        query = build_query(bbox)
        payload = fetch_overpass(query)
        raw_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        print(f"[INFO] Saved raw Overpass response to {raw_path}")

    roads_gdf, restrictions_gdf, issues_gdf = run_qa(payload, bbox)

    if gpkg_path.exists():
        gpkg_path.unlink()

    roads_gdf.to_file(gpkg_path, layer="roads", driver="GPKG", engine="pyogrio")
    restrictions_gdf.to_file(gpkg_path, layer="restrictions", driver="GPKG", engine="pyogrio")
    issues_with_geom = issues_gdf[issues_gdf.geometry.notna()].copy()
    issues_with_geom.to_file(gpkg_path, layer="qa_issues", driver="GPKG", engine="pyogrio")

    # Export CSV without geometry column (utf-8-sig keeps Vietnamese accents intact in Excel)
    issues_df = pd.DataFrame(issues_gdf.drop(columns=["geometry"]))
    issues_df.to_csv(csv_path, index=False, encoding="utf-8-sig")

    print(f"\n[DONE] BBox: {bbox}")
    print(f"  - Roads fetched        : {len(roads_gdf)}")
    print(f"  - Restrictions fetched : {len(restrictions_gdf)}")
    print(f"  - Total QA issues      : {len(issues_gdf)} ({len(issues_with_geom)} mapped in GPKG)")
    print(f"  - GeoPackage           : {gpkg_path}")
    print(f"  - CSV report           : {csv_path}")

    if not issues_df.empty:
        print("\nIssue breakdown:")
        summary = (
            issues_df.groupby(["rule_id", "severity"])
            .size()
            .reset_index(name="count")
            .sort_values("count", ascending=False)
        )
        print(summary.to_string(index=False))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
