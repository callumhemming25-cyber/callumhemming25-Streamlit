import pandas as pd
import requests
import streamlit as st
from statsbombpy import sb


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
