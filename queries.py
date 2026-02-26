OVERVIEW_TOTALS = """
SELECT
  COUNT(*) AS total_states,
  COUNT(DISTINCT metadata_id) AS total_entities,
  date(MIN(last_updated_ts), 'unixepoch') AS first_record,
  date(MAX(last_updated_ts), 'unixepoch') AS last_record
FROM states;
"""

OVERVIEW_BY_DOMAIN = """
SELECT
  CASE
    WHEN m.entity_id LIKE 'sensor.%'         THEN 'sensor'
    WHEN m.entity_id LIKE 'device_tracker.%' THEN 'device_tracker'
    WHEN m.entity_id LIKE 'binary_sensor.%'  THEN 'binary_sensor'
    WHEN m.entity_id LIKE 'switch.%'         THEN 'switch'
    WHEN m.entity_id LIKE 'light.%'          THEN 'light'
    WHEN m.entity_id LIKE 'climate.%'        THEN 'climate'
    WHEN m.entity_id LIKE 'cover.%'          THEN 'cover'
    ELSE 'other'
  END AS domain,
  COUNT(*) AS total_states,
  ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM states), 2) AS pct
FROM states s
JOIN states_meta m ON s.metadata_id = m.metadata_id
GROUP BY domain
ORDER BY total_states DESC;
"""

OVERVIEW_BY_MONTH = """
SELECT
  strftime('%Y-%m', last_updated_ts, 'unixepoch') AS month,
  COUNT(*) AS total_states
FROM states
GROUP BY month
ORDER BY month;
"""

DEVICE_TRACKERS = """
SELECT
  m.entity_id,
  COUNT(*) AS total_states,
  ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM states), 2) AS pct_total,
  date(MIN(s.last_updated_ts), 'unixepoch') AS first_seen,
  date(MAX(s.last_updated_ts), 'unixepoch') AS last_seen,
  ROUND((MAX(s.last_updated_ts) - MIN(s.last_updated_ts)) / NULLIF(COUNT(*) - 1, 0), 1) AS avg_seconds_between
FROM states s
JOIN states_meta m ON s.metadata_id = m.metadata_id
WHERE m.entity_id LIKE 'device_tracker.%'
GROUP BY m.entity_id
ORDER BY total_states DESC;
"""

ENERGY_SENSORS = """
SELECT
  m.entity_id,
  COUNT(*) AS total_states,
  ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM states), 2) AS pct_total,
  date(MIN(s.last_updated_ts), 'unixepoch') AS first_seen,
  date(MAX(s.last_updated_ts), 'unixepoch') AS last_seen,
  ROUND((MAX(s.last_updated_ts) - MIN(s.last_updated_ts)) / NULLIF(COUNT(*) - 1, 0), 1) AS avg_seconds_between
FROM states s
JOIN states_meta m ON s.metadata_id = m.metadata_id
WHERE m.entity_id LIKE 'sensor.%'
  AND (
    m.entity_id LIKE '%shelly%'
    OR m.entity_id LIKE '%voltaje%'
    OR m.entity_id LIKE '%intensidad%'
    OR m.entity_id LIKE '%potencia%'
    OR m.entity_id LIKE '%consumo%'
    OR m.entity_id LIKE '%voltage%'
    OR m.entity_id LIKE '%current%'
    OR m.entity_id LIKE '%power%'
    OR m.entity_id LIKE '%energia%'
    OR m.entity_id LIKE '%energy%'
    OR m.entity_id LIKE '%watt%'
    OR m.entity_id LIKE '%amper%'
    OR m.entity_id LIKE '%setup_sergio%'
  )
GROUP BY m.entity_id
ORDER BY total_states DESC;
"""

FULL_RANKING = """
SELECT
  m.entity_id,
  SUBSTR(m.entity_id, 1, INSTR(m.entity_id, '.') - 1) AS domain,
  COUNT(*) AS total_states,
  ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM states), 2) AS pct_total,
  date(MIN(s.last_updated_ts), 'unixepoch') AS first_seen,
  date(MAX(s.last_updated_ts), 'unixepoch') AS last_seen,
  ROUND((MAX(s.last_updated_ts) - MIN(s.last_updated_ts)) / NULLIF(COUNT(*) - 1, 0), 1) AS avg_seconds_between
FROM states s
JOIN states_meta m ON s.metadata_id = m.metadata_id
GROUP BY m.entity_id
ORDER BY total_states DESC
LIMIT 200;
"""


def ENTITY_EVOLUTION(entity_id: str) -> str:
    safe = entity_id.replace("'", "''")
    return f"""
SELECT
  date(s.last_updated_ts, 'unixepoch') AS day,
  COUNT(*) AS total_states
FROM states s
JOIN states_meta m ON s.metadata_id = m.metadata_id
WHERE m.entity_id = '{safe}'
GROUP BY day
ORDER BY day;
"""
