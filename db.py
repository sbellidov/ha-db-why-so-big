import subprocess
import io
import pandas as pd
import streamlit as st

_SSH_CMD = ["ssh", "ha", "sqlite3", "-csv", "-header", "/config/home-assistant_v2.db"]


def run_query(sql: str, timeout: int = 120) -> pd.DataFrame:
    result = subprocess.run(
        _SSH_CMD,
        input=sql,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if result.returncode != 0:
        raise RuntimeError(f"SQLite error: {result.stderr.strip()}")
    if not result.stdout.strip():
        return pd.DataFrame()
    return pd.read_csv(io.StringIO(result.stdout))


@st.cache_data(ttl=600)
def cached_query(sql: str) -> pd.DataFrame:
    return run_query(sql)


def test_connection() -> bool:
    try:
        df = run_query("SELECT 1 AS ok;", timeout=10)
        return not df.empty
    except Exception:
        return False
