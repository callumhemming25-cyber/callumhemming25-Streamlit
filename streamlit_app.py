"""
Football Analytics Portfolio — Multi-Page Streamlit App
-------------------------------------------------------
Combines three core scouting lanes using st.navigation():
  1. Opposition Analysis (PPDA vs. High Turnovers)
  2. Player Profiles (Positional Percentile Ranks)
  3. Recruitment Dashboard (Filterable Shortlist & Scatter Plot)

Run locally:
    streamlit run app.py
"""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Football Analytics Portfolio",
    page_icon="⚽",
    layout="wide",
)


# ---------------------------------------------------------------------------
# SHARED DATA LOADERS (Replace with pd.read_csv(...) when ready)
# ---------------------------------------------------------------------------
@st.cache_data
def load_opposition_data() -> pd.DataFrame:
    """Mock league-wide pressing data for demonstration."""
    data = [
        ("Dorking Wanderers", 7.8, 9.4, 310, "High Press"),
        ("Truro City", 9.2, 8.1, 345, "High Press"),
        ("Port Vale", 10.4, 6.8, 390, "Mid-Block"),
        ("Bristol Rovers", 12.6, 5.2, 440, "Low Block"),
        ("Horsham", 11.8, 6.1, 415, "Mid-Block"),
        ("Weston-super-Mare", 13.5, 4.9, 465, "Low Block"),
        ("Aldershot Town", 8.5, 8.9, 330, "High Press"),
        ("Barnet", 9.9, 7.4, 370, "Mid-Block"),
        ("York City", 11.1, 5.8, 405, "Mid-Block"),
        ("Woking", 14.2, 4.3, 490, "Low Block"),
    ]
    return pd.DataFrame(
        data,
        columns=[
            "Team",
            "PPDA",
            "High Turnovers / 90",
            "Passes Allowed / 90",
            "Block Archetype",
        ],
    )


@st.cache_data
def load_scouting_data() -> pd.DataFrame:
    """Mock scouting & per-90 player pool for Profiles and Recruitment."""
    data = [
        ("Alfie Rutherford", "Dorking Wanderers", "Striker", 28, 1620, 0.54, 0.19, 1.4, 2.8, 17.5, 4.9, 68, "Sign"),
        ("Ellis Harrison", "Bristol Rovers", "Striker", 32, 1180, 0.31, 0.08, 0.8, 1.2, 11.4, 5.6, 52, "Monitor"),
        ("Christian Oxlade-Chamberlain", "Truro City", "Centre Back", 28, 1890, 0.07, 0.14, 1.3, 3.1, 13.8, 2.6, 76, "Sign"),
        ("Callum Webb", "Aldershot Town", "Striker", 22, 1450, 0.46, 0.15, 1.2, 3.4, 18.2, 3.1, 71, "Sign"),
        ("Jordan Reid", "Woking", "Striker", 25, 1710, 0.42, 0.11, 0.9, 2.1, 14.0, 4.4, 65, "Monitor"),
        ("Max Turner", "Oldham Athletic", "Striker", 23, 1680, 0.49, 0.16, 1.5, 2.7, 15.9, 3.8, 77, "Sign"),
        ("Samir Patel", "Maidenhead United", "Midfielder", 21, 1530, 0.16, 0.24, 2.3, 3.6, 19.6, 1.5, 79, "Sign"),
        ("Liam O'Connor", "Barnet", "Midfielder", 27, 2040, 0.21, 0.28, 2.6, 2.9, 16.4, 2.0, 81, "Sign"),
        ("Toby Grant", "Wealdstone", "Midfielder", 24, 1320, 0.12, 0.18, 1.8, 2.5, 17.1, 1.8, 74, "Monitor"),
        ("Benji Mensah", "Ebbsfleet United", "Wing-Back", 20, 1410, 0.11, 0.22, 2.1, 4.2, 16.9, 1.4, 75, "Sign"),
        ("Connor Walsh", "Eastleigh", "Wing-Back", 26, 1860, 0.08, 0.19, 1.9, 3.3, 14.7, 2.1, 72, "Monitor"),
        ("Kieran Doyle", "York City", "Centre Back", 24, 2100, 0.06, 0.05, 0.6, 1.9, 10.8, 4.8, 80, "Sign"),
        ("Ethan Miles", "Halifax Town", "Centre Back", 27, 1750, 0.05, 0.04, 0.5, 1.4, 9.6, 5.2, 74, "Monitor"),
        ("Noah Griffiths", "Southend United", "Centre Back", 19, 930, 0.04, 0.06, 0.7, 2.4, 11.2, 3.7, 73, "Monitor"),
        ("Daniel Adeyemi", "Hartlepool United", "Centre Back", 31, 1340, 0.08, 0.03, 0.4, 1.0, 8.9, 5.5, 66, "Pass"),
    ]
    return pd.DataFrame(
        data,
        columns=[
            "Player",
            "Club",
            "Position",
            "Age",
            "Minutes",
            "xG / 90",
            "xA / 90",
            "Key Passes / 90",
            "Progressive Carries / 90",
            "Pressures / 90",
            "Aerial Duels Won / 90",
            "Pass Completion %",
            "Verdict",
        ],
    )


# ---------------------------------------------------------------------------
# PAGE 1: OPPOSITION ANALYSIS
# ---------------------------------------------------------------------------
def opposition_analysis_page() -> None:
    st.title("🛡️ Opposition Analysis")
    st.caption("Pre-match pressing intensity & build-up disruption profile (sample data).")

    df = load_opposition_data()

    target_team = st.sidebar.selectbox(
        "Highlight Opponent",
        options=df["Team"].tolist(),
        index=df["Team"].tolist().index("Port Vale"),
    )

    avg_ppda = df["PPDA"].mean()
    avg_ht = df["High Turnovers / 90"].mean()
    target_row = df.loc[df["Team"] == target_team].iloc[0]

    # KPI Row
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Opponent", target_row["Team"])
    c2.metric("PPDA", f"{target_row['PPDA']:.1f}", delta=f"{target_row['PPDA'] - avg_ppda:+.1f} vs avg", delta_color="inverse")
    c3.metric("High Turnovers / 90", f"{target_row['High Turnovers / 90']:.1f}", delta=f"{target_row['High Turnovers / 90'] - avg_ht:+.1f} vs avg")
    c4.metric("Block Archetype", target_row["Block Archetype"])

    st.divider()

    # Interactive Pressing Scatter Plot
    df["Status"] = np.where(df["Team"] == target_team, "Selected Opponent", "League Baseline")
    fig = px.scatter(
        df,
        x="PPDA",
        y="High Turnovers / 90",
        color="Status",
        color_discrete_map={"Selected Opponent": "#e63946", "League Baseline": "#457b9d"},
        text="Team",
        size="Passes Allowed / 90",
        hover_data=["Block Archetype", "Passes Allowed / 90"],
        template="plotly_white",
        height=500,
    )
    fig.update_traces(textposition="top center", marker=dict(line=dict(width=1, color="white")))
    fig.add_vline(x=avg_ppda, line_dash="dash", line_color="gray", annotation_text="League Avg PPDA")
    fig.add_hline(y=avg_ht, line_dash="dash", line_color="gray", annotation_text="League Avg Turnovers")
    fig.update_xaxes(autorange="reversed", title="PPDA (Lower = More Aggressive Press)")
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("League Pressing Table")
    st.dataframe(df.drop(columns=["Status"]).sort_values("PPDA"), use_container_width=True, hide_index=True)


# ---------------------------------------------------------------------------
# PAGE 2: PLAYER PROFILES
# ---------------------------------------------------------------------------
def player_profiles_page() -> None:
    st.title("📋 Player Profiles")
    st.caption("Positional percentile rankings benchmarked against the sample player pool.")

    df = load_scouting_data()
    metrics = [
        "xG / 90",
        "xA / 90",
        "Key Passes / 90",
        "Progressive Carries / 90",
        "Pressures / 90",
        "Aerial Duels Won / 90",
        "Pass Completion %",
    ]

    selected_player = st.sidebar.selectbox("Select Player", options=df["Player"].tolist())
    player_row = df.loc[df["Player"] == selected_player].iloc[0]

    # Calculate percentiles within the player's position group
    peer_df = df[df["Position"] == player_row["Position"]].copy()
    percentiles = [
        int(round(peer_df[m].rank(pct=True).loc[player_row.name] * 100))
        for m in metrics
    ]
    raw_values = [player_row[m] for m in metrics]

    # Header Summary
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Club", player_row["Club"])
    c2.metric("Position", player_row["Position"])
    c3.metric("Age / Mins", f"{player_row['Age']} yrs | {player_row['Minutes']:,}'")
    c4.metric("Scout Verdict", player_row["Verdict"])

    st.divider()

    # Horizontal Percentile Bar Chart
    colors = ["#2a9d8f" if p >= 75 else "#e9c46a" if p >= 40 else "#e76f51" for p in percentiles]
    fig = go.Figure(
        go.Bar(
            x=percentiles,
            y=metrics,
            orientation="h",
            marker_color=colors,
            text=[f"{p}th  ({r})" for p, r in zip(percentiles, raw_values)],
            textposition="outside",
        )
    )
    fig.add_vline(x=50, line_dash="dash", line_color="gray", annotation_text="Median (50th)")
    fig.update_layout(
        title=f"{selected_player} — Percentile Rank vs. {player_row['Position']}s",
        xaxis=dict(title="Percentile Rank (0–100)", range=[0, 118]),
        yaxis=dict(autorange="reversed"),
        template="plotly_white",
        height=460,
    )
    st.plotly_chart(fig, use_container_width=True)


# ---------------------------------------------------------------------------
# PAGE 3: RECRUITMENT DASHBOARD
# ---------------------------------------------------------------------------
def recruitment_dashboard_page() -> None:
    st.title("🎯 Recruitment Dashboard")
    st.caption("Filter the shortlist by age, minutes, position, and compare role metrics.")

    df = load_scouting_data()
    metric_options = [
        "xG / 90",
        "xA / 90",
        "Key Passes / 90",
        "Progressive Carries / 90",
        "Pressures / 90",
        "Aerial Duels Won / 90",
        "Pass Completion %",
    ]

    st.sidebar.header("Shortlist Filters")
    age_range = st.sidebar.slider(
        "Age Range",
        int(df["Age"].min()),
        int(df["Age"].max()),
        (int(df["Age"].min()), int(df["Age"].max())),
    )
    min_minutes = st.sidebar.slider("Minimum Minutes", 0, int(df["Minutes"].max()), 900, step=50)
    all_positions = sorted(df["Position"].unique().tolist())
    selected_positions = st.sidebar.multiselect("Position / Role", all_positions, default=all_positions)

    st.sidebar.divider()
    x_metric = st.sidebar.selectbox("X-Axis Metric", metric_options, index=0)
    y_metric = st.sidebar.selectbox("Y-Axis Metric", metric_options, index=4)

    filtered = df[
        df["Age"].between(age_range[0], age_range[1])
        & (df["Minutes"] >= min_minutes)
        & (df["Position"].isin(selected_positions))
    ].copy()

    # KPI Row
    k1, k2, k3 = st.columns(3)
    k1.metric("Shortlisted Players", len(filtered))
    k2.metric("Average Age", f"{filtered['Age'].mean():.1f}" if not filtered.empty else "—")
    k3.metric("Average Minutes", f"{filtered['Minutes'].mean():,.0f}" if not filtered.empty else "—")

    st.divider()

    if filtered.empty:
        st.warning("No players match those filters. Broaden the sidebar sliders to view candidates.")
        return

    fig = px.scatter(
        filtered,
        x=x_metric,
        y=y_metric,
        color="Position",
        size="Minutes",
        hover_name="Player",
        hover_data=["Club", "Age", "Minutes", "Verdict"],
        template="plotly_white",
        height=460,
    )
    fig.update_traces(marker=dict(line=dict(width=1, color="white")))
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Filtered Shortlist")
    st.dataframe(filtered.sort_values(x_metric, ascending=False), use_container_width=True, hide_index=True)


# ---------------------------------------------------------------------------
# NAVIGATION ROUTER
# ---------------------------------------------------------------------------
pages = {
    "Scouting & Analytics": [
        st.Page(opposition_analysis_page, title="Opposition Analysis", icon="🛡️", default=True),
        st.Page(player_profiles_page, title="Player Profiles", icon="📋"),
        st.Page(recruitment_dashboard_page, title="Recruitment Dashboard", icon="🎯"),
    ]
}

nav = st.navigation(pages, position="sidebar")
nav.run()


from utils.google_drive_loaders import load_google_sheet, load_pdfs_from_folder

# 1. Load your scouting spreadsheet
df_scouting = load_google_sheet(st.secrets["https://docs.google.com/spreadsheets/d/1--1ek6XEFQk5ky6nvhqcLvL2Iq5Ni4PToas2Eu1O0T0/edit?gid=0#gid=0"])
st.dataframe(df_scouting, use_container_width=True, hide_index=True)

# 2. Load and search your scouting report PDFs
df_pdfs = load_pdfs_from_folder(st.secrets["https://docs.google.com/spreadsheets/d/1--1ek6XEFQk5ky6nvhqcLvL2Iq5Ni4PToas2Eu1O0T0/edit?gid=0#gid=0"])
search_term = st.text_input("Filter PDF scout reports by keyword (e.g., player name)")

for _, row in df_pdfs.iterrows():
    if search_term.lower() in row["File Name"].lower() or search_term.lower() in row["Text"].lower():
        with st.expander(f"📄 {row['File Name']}"):
            if row["Link"]:
                st.markdown(f"[Open original PDF in Google Drive]({row['Link']})")
            st.write(row["Text"][:1500] + ("..." if len(row["Text"]) > 1500 else ""))


from utils.google_drive_loaders import (
    google_secrets_configured,
    load_google_sheet,
    load_pdfs_from_folder,

def scout_reports_page() -> None:
    st.title("Scout Reports (Google Drive PDFs)")
    st.caption("Live searchable feed of PDF scouting reports stored in Google Drive.")

    if not google_secrets_configured():
        st.warning(
            "Add `gcp_service_account` and `DRIVE_PDF_FOLDER_ID` in "
            "Streamlit Cloud Settings -> Secrets to load your PDFs."
        )
        return

    try:
        df_pdfs = load_pdfs_from_folder(st.secrets["DRIVE_PDF_FOLDER_ID"])
    except Exception as exc:
        st.error(f"Could not load PDFs from Google Drive: {exc}")
        return

    if df_pdfs.empty:
        st.info("No PDF files found in the configured Google Drive folder.")
        return

    search = st.text_input("Search reports by player, club, or keyword")
    matches = 0

    for _, row in df_pdfs.iterrows():
        haystack = f"{row['File Name']} {row['Text']}".lower()
        if not search or search.lower() in haystack:
            matches += 1
            with st.expander(f"PDF: {row['File Name']}"):
                if row["Link"]:
                    st.markdown(f"[Open original PDF in Google Drive]({row['Link']})")
                preview = row["Text"].strip()
                st.write(preview[:1800] + ("..." if len(preview) > 1800 else ""))

    if matches == 0:
        st.info("No PDF reports matched your search term.")
)

pages = {
    "Scouting & Analytics": [
        st.Page(opposition_analysis_page, title="Opposition Analysis", icon="🛡️", default=True),
        st.Page(player_profiles_page, title="Player Profiles", icon="📋"),
        st.Page(recruitment_dashboard_page, title="Recruitment Dashboard", icon="🎯"),
        st.Page(scout_reports_page, title="Scout Reports (PDFs)", icon="📄"),
    ]
}
