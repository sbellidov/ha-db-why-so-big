#!/usr/bin/env python3
"""
Extrae datos del Pi vía SSH y los guarda como JSON en data/.
Ejecutar una vez para poblar la caché; volver a ejecutar para actualizar.

Uso:
    uv run python fetch_data.py
"""

import subprocess
import io
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)

SSH_CMD = ["ssh", "ha", "sqlite3", "-csv", "-header", "/config/home-assistant_v2.db"]

# ─── helpers ─────────────────────────────────────────────────────────────────

def run(sql: str, timeout: int = 600) -> pd.DataFrame:
    result = subprocess.run(
        SSH_CMD, input=sql, capture_output=True, text=True, timeout=timeout
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())
    if not result.stdout.strip():
        return pd.DataFrame()
    return pd.read_csv(io.StringIO(result.stdout))


def save(name: str, df: pd.DataFrame) -> None:
    path = DATA_DIR / f"{name}.json"
    df.to_json(path, orient="records", indent=2, force_ascii=False)
    kb = path.stat().st_size // 1024
    print(f"  ✓  {name}.json  — {len(df):,} filas, {kb} KB")


def step(n: int, total: int, desc: str) -> None:
    print(f"\n[{n}/{total}] {desc} ...", flush=True)


# ─── queries ─────────────────────────────────────────────────────────────────

STEPS = 7

def fetch_totals():
    step(1, STEPS, "Totales globales")
    df = run("""
        SELECT
          COUNT(*)                                    AS total_states,
          COUNT(DISTINCT metadata_id)                 AS total_entities,
          date(MIN(last_updated_ts), 'unixepoch')     AS first_record,
          date(MAX(last_updated_ts), 'unixepoch')     AS last_record
        FROM states;
    """)
    save("overview_totals", df)


def fetch_by_domain():
    step(2, STEPS, "Distribución por dominio")
    df = run("""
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
          COUNT(*)                                            AS total_states,
          ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM states), 2) AS pct
        FROM states s
        JOIN states_meta m ON s.metadata_id = m.metadata_id
        GROUP BY domain
        ORDER BY total_states DESC;
    """)
    save("overview_by_domain", df)


def fetch_by_month():
    step(3, STEPS, "Crecimiento mensual (puede tardar varios minutos)")
    df = run("""
        SELECT
          strftime('%Y-%m', last_updated_ts, 'unixepoch') AS month,
          COUNT(*)                                         AS total_states
        FROM states
        GROUP BY month
        ORDER BY month;
    """)
    save("overview_by_month", df)


def fetch_device_trackers():
    step(4, STEPS, "Device trackers")
    df = run("""
        SELECT
          m.entity_id,
          COUNT(*)                                                         AS total_states,
          ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM states), 2)      AS pct_total,
          date(MIN(s.last_updated_ts), 'unixepoch')                        AS first_seen,
          date(MAX(s.last_updated_ts), 'unixepoch')                        AS last_seen,
          ROUND(
            (MAX(s.last_updated_ts) - MIN(s.last_updated_ts))
            / NULLIF(COUNT(*) - 1, 0), 1
          )                                                                AS avg_seconds_between
        FROM states s
        JOIN states_meta m ON s.metadata_id = m.metadata_id
        WHERE m.entity_id LIKE 'device_tracker.%'
        GROUP BY m.entity_id
        ORDER BY total_states DESC;
    """)
    save("device_trackers", df)


def fetch_energy_sensors():
    step(5, STEPS, "Sensores de energía")
    df = run("""
        SELECT
          m.entity_id,
          COUNT(*)                                                         AS total_states,
          ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM states), 2)      AS pct_total,
          date(MIN(s.last_updated_ts), 'unixepoch')                        AS first_seen,
          date(MAX(s.last_updated_ts), 'unixepoch')                        AS last_seen,
          ROUND(
            (MAX(s.last_updated_ts) - MIN(s.last_updated_ts))
            / NULLIF(COUNT(*) - 1, 0), 1
          )                                                                AS avg_seconds_between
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
    """)
    save("energy_sensors", df)


def fetch_full_ranking():
    step(6, STEPS, "Ranking general top 200")
    df = run("""
        SELECT
          m.entity_id,
          SUBSTR(m.entity_id, 1, INSTR(m.entity_id, '.') - 1)            AS domain,
          COUNT(*)                                                         AS total_states,
          ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM states), 2)      AS pct_total,
          date(MIN(s.last_updated_ts), 'unixepoch')                        AS first_seen,
          date(MAX(s.last_updated_ts), 'unixepoch')                        AS last_seen,
          ROUND(
            (MAX(s.last_updated_ts) - MIN(s.last_updated_ts))
            / NULLIF(COUNT(*) - 1, 0), 1
          )                                                                AS avg_seconds_between
        FROM states s
        JOIN states_meta m ON s.metadata_id = m.metadata_id
        GROUP BY m.entity_id
        ORDER BY total_states DESC
        LIMIT 200;
    """)
    save("full_ranking", df)
    return df


def fetch_evolution(ranking_df: pd.DataFrame):
    step(7, STEPS, "Evolución diaria top 50 entidades (query única, puede tardar)")
    top50 = ranking_df["entity_id"].head(50).tolist()
    ids_sql = ", ".join(f"'{e}'" for e in top50)
    df = run(f"""
        SELECT
          m.entity_id,
          date(s.last_updated_ts, 'unixepoch') AS day,
          COUNT(*)                              AS total_states
        FROM states s
        JOIN states_meta m ON s.metadata_id = m.metadata_id
        WHERE m.entity_id IN ({ids_sql})
        GROUP BY m.entity_id, day
        ORDER BY m.entity_id, day;
    """, timeout=600)
    save("evolution", df)


# ─── metadata ────────────────────────────────────────────────────────────────

def write_metadata():
    meta = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "updated_at_local": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    (DATA_DIR / "metadata.json").write_text(json.dumps(meta, indent=2))
    print(f"\n  ✓  metadata.json — {meta['updated_at_local']}")


# ─── main ────────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  HA DB — Extracción de datos")
    print("  DB: /config/home-assistant_v2.db  vía ssh ha")
    print("=" * 60)

    try:
        fetch_totals()
        fetch_by_domain()
        fetch_by_month()
        fetch_device_trackers()
        fetch_energy_sensors()
        ranking_df = fetch_full_ranking()
        fetch_evolution(ranking_df)
        write_metadata()
    except KeyboardInterrupt:
        print("\n\nInterrumpido por el usuario.")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Error: {e}")
        sys.exit(1)

    print("\n" + "=" * 60)
    print("  Extracción completada. Lanza la app con:")
    print("  uv run streamlit run app.py")
    print("=" * 60)


if __name__ == "__main__":
    main()
