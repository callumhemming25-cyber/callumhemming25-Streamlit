import json
from pathlib import Path
import pandas as pd
import requests
import streamlit as st
from statsbombpy import sb


# ---------------------------------------------------------------------------
# 1. LOCAL JSON REPORT LOADER
# ---------------------------------------------------------------------------
@st.cache_data(ttl=600)
def load_reports(folder_path: str, report_type: str | None = None) -> list[dict]:
    """Loads JSON reports from a folder, optionally filtered by report_type."""
    folder = Path(folder_path)
    if not folder.exists():
        return []

    reports = []
    for path in sorted(folder.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if report_type is None or data.get("report_type") == report_type:
            data["_filename"] = path.name
            reports.append(data)
    return reports


# ---------------------------------------------------------------------------
# 2. PUBLIC & CUSTOM API LOADERS
# ---------------------------------------------------------------------------
@st.cache_data(ttl=3600)
def fetch_statsbomb_matches(competition_id: int, season_id: int) -> pd.DataFrame:
    """Pulls public match data from StatsBomb Open Data (no API key needed)."""
    return sb.matches(competition_id=competition_id, season_id=season_id)


@st.cache_data(ttl=3600)
def fetch_custom_api(url: str, api_key: str | None = None) -> dict:
    """Generic cached GET helper for APIs that require a key (e.g., football-data.org)."""
    headers = {"X-Auth-Token": api_key} if api_key else {}
    response = requests.get(url, headers=headers, timeout=15)
    response.raise_for_status()
    return response.json()


# ---------------------------------------------------------------------------
# 3. STREAMLIT UI: SWITCH BETWEEN LOCAL REPORTS, STATSBOMB & CUSTOM API
# ---------------------------------------------------------------------------
data_source = st.sidebar.radio(
    "Data Source",
    options=["Local JSON Reports", "StatsBomb Open Data", "Custom API"],
)

if data_source == "Local JSON Reports":
    reports = load_reports("02-player-profiles/data", report_type="player")
    if not reports:
        st.warning("No player JSON reports found in `02-player-profiles/data/`.")
    else:
        selected = st.sidebar.selectbox(
            "Select Report",
            reports,
            format_func=lambda r: (
                f"{r['meta'].get('title', 'Untitled')} "
                f"({r['meta'].get('date') or r['meta'].get('date_scouted', '')})"
            ),
        )

        meta = selected["meta"]
        st.title(meta.get("title", "Player Report"))
        st.caption(
            f"{meta.get('club', '')} | "
            f"{meta.get('position_or_formation') or meta.get('position', '')} | "
            f"{meta.get('summary_tag') or meta.get('verdict', '')}"
        )

        for section in selected.get("sections", []):
            with st.expander(section["title"], expanded=True):
                for item in section["items"]:
                    st.markdown(f"* {item}")

elif data_source == "StatsBomb Open Data":
    st.title("StatsBomb Open Data Matches")
    comp_id = st.sidebar.number_input("Competition ID", value=43, step=1)
    season_id = st.sidebar.number_input("Season ID", value=106, step=1)

    if st.sidebar.button("Fetch Matches"):
        try:
            df_matches = fetch_statsbomb_matches(int(comp_id), int(season_id))
            st.success(f"Loaded {len(df_matches)} matches.")
            st.dataframe(df_matches, use_container_width=True, hide_index=True)
        except Exception as exc:
            st.error(f"Could not fetch StatsBomb data: {exc}")

elif data_source == "Custom API":
    st.title("Custom Football API")
    api_url = st.sidebar.text_input("Endpoint URL")
    api_key = st.secrets.get("FOOTBALL_API_KEY") or st.sidebar.text_input(
        "API Key (optional)", type="password"
    )

    if st.sidebar.button("Fetch API Data") and api_url:
        try:
            payload = fetch_custom_api(api_url, api_key=api_key or None)
            st.json(payload)
        except Exception as exc:
            st.error(f"API request failed: {exc}")
