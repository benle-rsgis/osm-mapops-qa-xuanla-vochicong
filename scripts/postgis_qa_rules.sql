-- Automated QA/QC rules in PostgreSQL/PostGIS for Xuan La - Vo Chi Cong - Nguyen Hoang Ton - Ngoai Giao Doan.
-- Expected tables (imported from outputs/osm_data.gpkg via ogr2ogr):
--   public.osm_roads         (geom in EPSG:4326)
--   public.osm_restrictions  (geom in EPSG:4326)

CREATE EXTENSION IF NOT EXISTS postgis;

-- Helpful spatial indexes
CREATE INDEX IF NOT EXISTS idx_osm_roads_geom
    ON public.osm_roads USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_osm_roads_geom_32648
    ON public.osm_roads USING GIST (ST_Transform(geom, 32648));

DROP VIEW IF EXISTS public.qa_postgis_issues;

CREATE VIEW public.qa_postgis_issues AS

-- 1. Missing core routing tags on major roads
SELECT
    'MISSING_CORE_TAGS'::text AS rule_id,
    'medium'::text            AS severity,
    'way'::text               AS osm_type,
    r.osm_id::bigint          AS osm_id,
    r.highway,
    COALESCE(r.name, '')      AS name,
    CONCAT_WS(
        ', ',
        CASE WHEN NULLIF(TRIM(r.lanes), '')   IS NULL THEN 'lanes'   END,
        CASE WHEN NULLIF(TRIM(r.oneway), '')  IS NULL THEN 'oneway'  END,
        CASE WHEN NULLIF(TRIM(r.surface), '') IS NULL THEN 'surface' END
    )                         AS detail,
    ST_LineInterpolatePoint(ST_LineMerge(r.geom), 0.5) AS geom
FROM public.osm_roads r
WHERE r.highway IN (
    'trunk', 'trunk_link', 'primary', 'primary_link',
    'secondary', 'secondary_link', 'tertiary'
)
  AND (
      NULLIF(TRIM(r.lanes), '') IS NULL
      OR NULLIF(TRIM(r.oneway), '') IS NULL
      OR NULLIF(TRIM(r.surface), '') IS NULL
  )

UNION ALL

-- 2. Access vs. maxspeed semantic conflicts (e.g., motorcar=no + maxspeed:motorcar=60)
SELECT
    'ACCESS_SPEED_CONFLICT',
    'high',
    'way',
    r.osm_id::bigint,
    r.highway,
    COALESCE(r.name, ''),
    CONCAT_WS(
        '; ',
        CASE WHEN r.motorcar = 'no' AND NULLIF(TRIM(r.maxspeed_motorcar), '') IS NOT NULL
             THEN 'motorcar=no with maxspeed:motorcar=' || r.maxspeed_motorcar END,
        CASE WHEN r.motorcycle = 'no' AND NULLIF(TRIM(r.maxspeed_motorcycle), '') IS NOT NULL
             THEN 'motorcycle=no with maxspeed:motorcycle=' || r.maxspeed_motorcycle END,
        CASE WHEN r.hgv = 'no' AND NULLIF(TRIM(r.maxspeed_hgv), '') IS NOT NULL
             THEN 'hgv=no with maxspeed:hgv=' || r.maxspeed_hgv END,
        CASE WHEN r.bicycle = 'no' AND NULLIF(TRIM(r.maxspeed_bicycle), '') IS NOT NULL
             THEN 'bicycle=no with maxspeed:bicycle=' || r.maxspeed_bicycle END
    ),
    ST_LineInterpolatePoint(ST_LineMerge(r.geom), 0.5)
FROM public.osm_roads r
WHERE COALESCE(r.highway, '') NOT IN ('construction', 'proposed')
  AND (
       (r.motorcar = 'no'   AND NULLIF(TRIM(r.maxspeed_motorcar), '')   IS NOT NULL)
    OR (r.motorcycle = 'no' AND NULLIF(TRIM(r.maxspeed_motorcycle), '') IS NOT NULL)
    OR (r.hgv = 'no'        AND NULLIF(TRIM(r.maxspeed_hgv), '')        IS NOT NULL)
    OR (r.bicycle = 'no'    AND NULLIF(TRIM(r.maxspeed_bicycle), '')    IS NOT NULL)
  )

UNION ALL

-- 3a. One-way turn:lanes slot count vs. lanes mismatch
SELECT
    'TURN_LANES_COUNT_MISMATCH',
    'high',
    'way',
    r.osm_id::bigint,
    r.highway,
    COALESCE(r.name, ''),
    'turn:lanes=' || r.turn_lanes || ' ('
        || array_length(string_to_array(r.turn_lanes, '|'), 1)
        || ' slots) vs lanes=' || r.lanes,
    ST_LineInterpolatePoint(ST_LineMerge(r.geom), 0.5)
FROM public.osm_roads r
WHERE COALESCE(r.highway, '') NOT IN ('construction', 'proposed')
  AND r.oneway IN ('yes', '-1', '1', 'true')
  AND NULLIF(TRIM(r.turn_lanes), '') IS NOT NULL
  AND TRIM(r.lanes) ~ '^[0-9]+$'
  AND array_length(string_to_array(r.turn_lanes, '|'), 1) <> TRIM(r.lanes)::integer

UNION ALL

-- 3b. Non-oneway using un-directed turn:lanes
SELECT
    'TURN_LANES_DIRECTION_AMBIGUOUS',
    'medium',
    'way',
    r.osm_id::bigint,
    r.highway,
    COALESCE(r.name, ''),
    'Non-oneway road uses turn:lanes instead of :forward/:backward',
    ST_LineInterpolatePoint(ST_LineMerge(r.geom), 0.5)
FROM public.osm_roads r
WHERE COALESCE(r.highway, '') NOT IN ('construction', 'proposed')
  AND COALESCE(r.oneway, '') NOT IN ('yes', '-1', '1', 'true')
  AND NULLIF(TRIM(r.turn_lanes), '') IS NOT NULL

UNION ALL

-- 3c. Directional turn:lanes:forward / :backward count mismatch
SELECT
    'TURN_LANES_COUNT_MISMATCH',
    'high',
    'way',
    r.osm_id::bigint,
    r.highway,
    COALESCE(r.name, ''),
    'turn:lanes:forward (' || r.turn_lanes_forward || ') vs lanes:forward=' || r.lanes_forward,
    ST_LineInterpolatePoint(ST_LineMerge(r.geom), 0.5)
FROM public.osm_roads r
WHERE COALESCE(r.highway, '') NOT IN ('construction', 'proposed')
  AND NULLIF(TRIM(r.turn_lanes_forward), '') IS NOT NULL
  AND TRIM(r.lanes_forward) ~ '^[0-9]+$'
  AND array_length(string_to_array(r.turn_lanes_forward, '|'), 1) <> TRIM(r.lanes_forward)::integer

UNION ALL

SELECT
    'TURN_LANES_COUNT_MISMATCH',
    'high',
    'way',
    r.osm_id::bigint,
    r.highway,
    COALESCE(r.name, ''),
    'turn:lanes:backward (' || r.turn_lanes_backward || ') vs lanes:backward=' || r.lanes_backward,
    ST_LineInterpolatePoint(ST_LineMerge(r.geom), 0.5)
FROM public.osm_roads r
WHERE COALESCE(r.highway, '') NOT IN ('construction', 'proposed')
  AND NULLIF(TRIM(r.turn_lanes_backward), '') IS NOT NULL
  AND TRIM(r.lanes_backward) ~ '^[0-9]+$'
  AND array_length(string_to_array(r.turn_lanes_backward, '|'), 1) <> TRIM(r.lanes_backward)::integer

UNION ALL

-- 4. Spatial dangling endpoints on active major roads inside inner bbox (0.5 m tolerance in EPSG:32648).
-- Note: Inner NOT EXISTS intentionally checks all rows in public.osm_roads so any loaded
-- highway IN ('construction', 'proposed') segments act as connectivity context (preventing false positives).
SELECT
    'DANGLING_ENDPOINT',
    'warning',
    'way',
    ep.osm_id::bigint,
    ep.highway,
    COALESCE(ep.name, ''),
    'Unconnected ' || ep.end_type || ' endpoint (>0.5 m from any other road in inner bbox)',
    ep.pt_geom
FROM (
    SELECT
        r.osm_id,
        r.highway,
        r.name,
        e.end_type,
        e.pt_geom
    FROM public.osm_roads r
    CROSS JOIN LATERAL ST_Dump(r.geom) AS d
    CROSS JOIN LATERAL (
        VALUES
            ('start', ST_StartPoint(d.geom)),
            ('end',   ST_EndPoint(d.geom))
    ) AS e(end_type, pt_geom)
    WHERE r.highway IN (
        'trunk', 'trunk_link', 'primary', 'primary_link',
        'secondary', 'secondary_link', 'tertiary'
    )
      AND NOT ST_IsClosed(d.geom)
      AND ST_Within(
          e.pt_geom,
          ST_MakeEnvelope(105.7925, 21.0585, 105.8115, 21.0725, 4326)
      )
) ep
WHERE NOT EXISTS (
    SELECT 1
    FROM public.osm_roads other
    WHERE other.osm_id <> ep.osm_id
      AND ST_DWithin(
          ST_Transform(ep.pt_geom, 32648),
          ST_Transform(other.geom, 32648),
          0.5
      )
)

UNION ALL

-- 5. Incomplete restriction relations
SELECT
    'INVALID_RESTRICTION_RELATION',
    'high',
    'relation',
    rel.osm_id::bigint,
    'restriction',
    COALESCE(NULLIF(TRIM(rel.restriction_type), ''), '(unnamed)'),
    CONCAT_WS(
        '; ',
        CASE WHEN NULLIF(TRIM(rel.restriction_type), '') IS NULL THEN 'missing restriction tag' END,
        CASE WHEN rel.from_count = 0 THEN 'missing from' END,
        CASE WHEN rel.via_count  = 0 THEN 'missing via'  END,
        CASE WHEN rel.to_count   = 0 THEN 'missing to'   END
    ),
    rel.geom
FROM public.osm_restrictions rel
WHERE NULLIF(TRIM(rel.restriction_type), '') IS NULL
   OR rel.from_count = 0
   OR rel.via_count  = 0
   OR rel.to_count   = 0

UNION ALL

-- 6. Unrecognized tokens in 'except' tag
SELECT
    'RESTRICTION_UNKNOWN_EXCEPT',
    'medium',
    'relation',
    rel.osm_id::bigint,
    'restriction',
    COALESCE(NULLIF(TRIM(rel.restriction_type), ''), '(unnamed)'),
    'Unknown except value(s): ' || bad.bad_tokens,
    rel.geom
FROM public.osm_restrictions rel
CROSS JOIN LATERAL (
    SELECT string_agg(tok, ', ') AS bad_tokens
    FROM (
        SELECT LOWER(TRIM(t)) AS tok
        FROM unnest(string_to_array(COALESCE(rel.except_val, ''), ';')) AS t
        WHERE TRIM(t) <> ''
    ) tokens
    WHERE tok NOT IN (
        'bicycle', 'motorcycle', 'mofa', 'moped', 'bus', 'psv', 'taxi',
        'hgv', 'goods', 'motorcar', 'motor_vehicle', 'emergency', 'foot',
        'agricultural', 'destination', 'delivery', 'electric_bicycle'
    )
) bad
WHERE bad.bad_tokens IS NOT NULL;

-- Quick summary check (run manually after creating the view):
-- SELECT rule_id, severity, COUNT(*) AS issue_count
-- FROM public.qa_postgis_issues
-- GROUP BY rule_id, severity
-- ORDER BY issue_count DESC;