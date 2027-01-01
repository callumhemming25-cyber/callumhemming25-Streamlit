"""Football analytics portfolio with a searchable Google Drive scout-report page.

Run locally with: streamlit run streamlit_app.py
"""

import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.google_drive_loaders import (
    google_secrets_configured,
    load_google_sheet,
    load_pdfs_from_folder,
)

st.set_page_config(
    page_title="Football Analytics Portfolio",
    page_icon="⚽",
    layout="wide",
)


@st.cache_data
def load_opposition_data() -> pd.DataFrame:
    """Return sample league-wide pressing data for the demo dashboard."""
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
        columns=["Team", "PPDA", "High Turnovers / 90", "Passes Allowed / 90", "Block Archetype"],
    )


@st.cache_data
def load_scouting_data() -> pd.DataFrame:
    """Return sample player data for the demo profile and recruitment pages."""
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
            "Player", "Club", "Position", "Age", "Minutes", "xG / 90", "xA / 90",
            "Key Passes / 90", "Progressive Carries / 90", "Pressures / 90",
            "Aerial Duels Won / 90", "Pass Completion %", "Verdict",
        ],
    )


PLAYER_METRICS = [
    "xG / 90",
    "xA / 90",
    "Key Passes / 90",
    "Progressive Carries / 90",
    "Pressures / 90",
    "Aerial Duels Won / 90",
    "Pass Completion %",
]


def _get_sheet_player_names(scouting_df: pd.DataFrame) -> tuple[list[str], str | None]:
    """Find distinct player names in a commonly named player column."""
    name_columns = {
        re.sub(r"[^a-z0-9]", "", str(column).casefold()): column
        for column in scouting_df.columns
    }
    column = next(
        (name_columns[key] for key in ("playername", "fullname", "player", "name") if key in name_columns),
        None,
    )
    if column is None:
        return [], None

    names = []
    seen = set()
    for value in scouting_df[column].dropna():
        name = str(value).strip()
        if name and name.casefold() not in seen:
            names.append(name)
            seen.add(name.casefold())
    return names, str(column)


def _names_in_text(text: str, player_names: list[str]) -> list[str]:
    """Return exact, whole-name matches, preferring longer names over nested ones."""
    normalized_text = re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").casefold()).strip()
    compact_text = normalized_text.replace(" ", "")
    found = []
    for name in player_names:
        aliases = set()
        normalized_name = re.sub(
            r"[^a-z0-9]+",
            " ",
            unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii").casefold(),
        ).strip()
        if normalized_name:
            aliases.add(normalized_name)
            aliases.add(normalized_name.replace(" ", ""))

            if "," in name:
                surname, given = (part.strip() for part in name.split(",", 1))
                reversed_name = re.sub(
                    r"[^a-z0-9]+",
                    " ",
                    unicodedata.normalize("NFKD", f"{given} {surname}")
                    .encode("ascii", "ignore")
                    .decode("ascii")
                    .casefold(),
                ).strip()
                if reversed_name:
                    aliases.add(reversed_name)
                    aliases.add(reversed_name.replace(" ", ""))

        matched = False
        for alias in aliases:
            if " " in alias:
                pattern = r"[\W_]*".join(re.escape(part) for part in alias.split())
                if re.search(rf"(?<![a-z0-9]){pattern}(?![a-z0-9])", normalized_text):
                    matched = True
                    break
            else:
                if re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", normalized_text):
                    matched = True
                    break
                if len(alias) >= 3 and re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", compact_text):
                    matched = True
                    break
        if matched:
            found.append(name)
    if not found:
        return []

    specific_matches = []
    for name in found:
        normalized_name = re.sub(
            r"[^a-z0-9]",
            "",
            unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii").casefold(),
        )
        contained_in_longer_name = any(
            name != other
            and (
                normalized_name
                and len(normalized_name) < len(re.sub(
                    r"[^a-z0-9]",
                    "",
                    unicodedata.normalize("NFKD", other).encode("ascii", "ignore").decode("ascii").casefold(),
                ))
                and normalized_name in re.sub(
                    r"[^a-z0-9]",
                    "",
                    unicodedata.normalize("NFKD", other).encode("ascii", "ignore").decode("ascii").casefold(),
                )
            )
            for other in found
        )
        if not contained_in_longer_name:
            specific_matches.append(name)
    return specific_matches


def identify_pdf_players(
    pdf_df: pd.DataFrame,
    scouting_df: pd.DataFrame,
) -> tuple[pd.DataFrame, str | None]:
    """Match PDF names to the sheet's player list; fall back to the PDF filename."""
    player_names, name_column = _get_sheet_player_names(scouting_df)
    identified = pdf_df.copy()
    players = []
    sources = []

    for _, report in identified.iterrows():
        filename = str(report.get("File Name", ""))
        text = f"{filename}\n{report.get('Text', '')}"
        matches = _names_in_text(filename, player_names)
        if not matches:
            matches = _names_in_text(text, player_names)

        if len(matches) == 1:
            players.append(matches[0])
            sources.append("Google Sheet name match")
        elif len(matches) > 1:
            players.append("Review: " + ", ".join(matches))
            sources.append("Multiple name matches")
        else:
            stem = Path(filename).stem
            stem = re.sub(r"[_-]+", " ", stem)
            stem = re.sub(
                r"^(?:(?:scout(?:ing)?|player)\s+report(?:\s+(?:for|on))?\s*)",
                "",
                stem,
                flags=re.IGNORECASE,
            )
            stem = re.sub(
                r"(?:(?:\s*[-_]\s*)?(?:scout(?:ing)?|player)\s+report(?:\s+(?:for|on))?)$",
                "",
                stem,
                flags=re.IGNORECASE,
            )
            player = re.sub(r"[\s_-]+", " ", stem).strip(" .") or "Unknown player"
            players.append(player)
            sources.append("PDF filename")

    identified["Player"] = players
    identified["Identified Via"] = sources
    return identified, name_column


def opposition_analysis_page() -> None:
    st.title("🛡️ Opposition Analysis")
    st.caption("Pre-match pressing intensity & build-up disruption profile (sample data).")
    df = load_opposition_data()
    teams = df["Team"].tolist()
    target_team = st.sidebar.selectbox(
        "Highlight Opponent", teams, index=teams.index("Port Vale")
    )
    avg_ppda = df["PPDA"].mean()
    avg_ht = df["High Turnovers / 90"].mean()
    target_row = df.loc[df["Team"] == target_team].iloc[0]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Opponent", target_row["Team"])
    c2.metric("PPDA", f"{target_row['PPDA']:.1f}", delta=f"{target_row['PPDA'] - avg_ppda:+.1f} vs avg", delta_color="inverse")
    c3.metric("High Turnovers / 90", f"{target_row['High Turnovers / 90']:.1f}", delta=f"{target_row['High Turnovers / 90'] - avg_ht:+.1f} vs avg")
    c4.metric("Block Archetype", target_row["Block Archetype"])
    st.divider()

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


def player_profiles_page() -> None:
    st.title("📋 Player Profiles")
    st.caption("Positional percentile rankings benchmarked against the sample player pool.")
    df = load_scouting_data()
    selected_player = st.sidebar.selectbox("Select Player", options=df["Player"].tolist())
    player_row = df.loc[df["Player"] == selected_player].iloc[0]
    peer_df = df[df["Position"] == player_row["Position"]]
    percentiles = [int(round(peer_df[m].rank(pct=True).loc[player_row.name] * 100)) for m in PLAYER_METRICS]
    raw_values = [player_row[m] for m in PLAYER_METRICS]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Club", player_row["Club"])
    c2.metric("Position", player_row["Position"])
    c3.metric("Age / Mins", f"{player_row['Age']} yrs | {player_row['Minutes']:,}'")
    c4.metric("Scout Verdict", player_row["Verdict"])
    st.divider()

    colors = ["#2a9d8f" if p >= 75 else "#e9c46a" if p >= 40 else "#e76f51" for p in percentiles]
    fig = go.Figure(go.Bar(
        x=percentiles,
        y=PLAYER_METRICS,
        orientation="h",
        marker_color=colors,
        text=[f"{p}th ({r})" for p, r in zip(percentiles, raw_values)],
        textposition="outside",
    ))
    fig.add_vline(x=50, line_dash="dash", line_color="gray", annotation_text="Median (50th)")
    fig.update_layout(
        title=f"{selected_player} — Percentile Rank vs. {player_row['Position']}s",
        xaxis=dict(title="Percentile Rank (0–100)", range=[0, 118]),
        yaxis=dict(autorange="reversed"),
        template="plotly_white",
        height=460,
    )
    st.plotly_chart(fig, use_container_width=True)


def recruitment_dashboard_page() -> None:
    st.title("🎯 Recruitment Dashboard")
    st.caption("Filter the sample shortlist by age, minutes, position, and compare role metrics.")
    df = load_scouting_data()
    st.sidebar.header("Shortlist Filters")
    age_range = st.sidebar.slider(
        "Age Range", int(df["Age"].min()), int(df["Age"].max()),
        (int(df["Age"].min()), int(df["Age"].max())),
    )
    min_minutes = st.sidebar.slider("Minimum Minutes", 0, int(df["Minutes"].max()), 900, step=50)
    all_positions = sorted(df["Position"].unique().tolist())
    selected_positions = st.sidebar.multiselect("Position / Role", all_positions, default=all_positions)
    st.sidebar.divider()
    x_metric = st.sidebar.selectbox("X-Axis Metric", PLAYER_METRICS, index=0)
    y_metric = st.sidebar.selectbox("Y-Axis Metric", PLAYER_METRICS, index=4)

    filtered = df[
        df["Age"].between(age_range[0], age_range[1])
        & (df["Minutes"] >= min_minutes)
        & df["Position"].isin(selected_positions)
    ].copy()
    k1, k2, k3 = st.columns(3)
    k1.metric("Shortlisted Players", len(filtered))
    k2.metric("Average Age", f"{filtered['Age'].mean():.1f}" if not filtered.empty else "—")
    k3.metric("Average Minutes", f"{filtered['Minutes'].mean():,.0f}" if not filtered.empty else "—")
    st.divider()
    if filtered.empty:
        st.warning("No players match those filters. Broaden the sidebar filters to view candidates.")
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


def scout_reports_page() -> None:
    st.title("📄 Scout Reports — Google Drive")
    st.caption("Search PDF reports and inspect the configured Google Sheet. Data refreshes every 10 minutes.")

    if not google_secrets_configured():
        st.warning("Configure the `[gcp_service_account]` credentials in Streamlit secrets to connect to Google.")
        return

    sheet_url = st.secrets.get("GOOGLE_SHEET_URL", "")
    folder_id = st.secrets.get("DRIVE_PDF_FOLDER_ID", "")
    if not sheet_url and not folder_id:
        st.warning("Add `GOOGLE_SHEET_URL` and/or `DRIVE_PDF_FOLDER_ID` to Streamlit secrets.")
        return

    scouting_df = pd.DataFrame()
    if sheet_url:
        st.subheader("Scouting Google Sheet")
        worksheet_index = st.secrets.get("GOOGLE_SHEET_WORKSHEET_INDEX", 0)
        try:
            if isinstance(worksheet_index, bool):
                raise ValueError("value must be a whole number")
            if isinstance(worksheet_index, int):
                parsed_worksheet_index = worksheet_index
            elif isinstance(worksheet_index, float):
                if not worksheet_index.is_integer():
                    raise ValueError("value must be a whole number")
                parsed_worksheet_index = int(worksheet_index)
            elif isinstance(worksheet_index, str) and re.fullmatch(r"[+-]?\d+", worksheet_index.strip()):
                parsed_worksheet_index = int(worksheet_index)
            else:
                raise ValueError("value must be a whole number")
            scouting_df = load_google_sheet(sheet_url, parsed_worksheet_index)
        except (TypeError, ValueError) as exc:
            st.error(f"GOOGLE_SHEET_WORKSHEET_INDEX must be a whole number: {exc}")
        except Exception as exc:
            st.error(f"Could not load the Google Sheet: {exc}")
        else:
            if scouting_df.empty:
                st.info("The configured worksheet has no data rows.")
            else:
                st.caption(f"Loaded {len(scouting_df):,} rows and {len(scouting_df.columns):,} columns.")
                st.dataframe(scouting_df, use_container_width=True, hide_index=True)
    else:
        st.info("No `GOOGLE_SHEET_URL` is configured; player matching will use PDF filenames.")

    st.divider()
    st.subheader("PDF Scout Reports")
    if not folder_id:
        st.info("No `DRIVE_PDF_FOLDER_ID` is configured; showing the Google Sheet only.")
        return

    try:
        pdf_df = load_pdfs_from_folder(folder_id)
    except Exception as exc:
        st.error(f"Could not load PDFs from Google Drive: {exc}")
        return
    if pdf_df.empty:
        st.info("No PDF files were found in the configured Drive folder.")
        return

    pdf_df, player_name_column = identify_pdf_players(pdf_df, scouting_df)
    if player_name_column is None:
        st.info("No recognized player-name column was found in the Sheet. Reports are grouped by their PDF filenames; use a `Player`, `Player Name`, `Full Name`, or `Name` column for name matching.")

    search = st.text_input("Search by player, club, keyword, or report filename")
    query = search.casefold().strip()
    matches = pdf_df[
        pdf_df.apply(
            lambda row: not query or query in f"{row['Player']} {row['File Name']} {row['Text']}".casefold(),
            axis=1,
        )
    ].copy()
    st.caption(f"Showing {len(matches):,} of {len(pdf_df):,} PDF files.")
    if matches.empty:
        st.info("No PDF reports matched your search.")
        return

    player_summary = (
        matches.groupby("Player", as_index=False, sort=True)
        .agg(
            **{
                "PDF Reports": ("File Name", "size"),
                "Identified Via": ("Identified Via", lambda values: ", ".join(sorted(set(values)))),
            }
        )
        .sort_values(["PDF Reports", "Player"], ascending=[False, True])
    )
    duplicate_count = int((player_summary["PDF Reports"] > 1).sum())
    if duplicate_count:
        st.warning(f"{duplicate_count} player(s) have multiple PDF reports. Their reports are grouped below.")
    else:
        st.success("No duplicate player reports found in the current results.")
    st.dataframe(player_summary, use_container_width=True, hide_index=True)

    for player, player_reports in matches.groupby("Player", sort=True):
        report_count = len(player_reports)
        label = f"{player} — {report_count} PDF report{'s' if report_count != 1 else ''}"
        if report_count > 1:
            label = f"🔁 {label}"
        with st.expander(label, expanded=report_count > 1):
            for _, report in player_reports.iterrows():
                st.markdown(f"**{report['File Name']}** · identified via {report['Identified Via']}")
                if report["Link"]:
                    st.markdown(f"[Open original PDF in Google Drive]({report['Link']})")
                if report["Error"]:
                    st.error(f"Could not extract this PDF: {report['Error']}")
                preview = str(report["Text"]).strip()
                if preview:
                    st.write(preview[:1800] + ("…" if len(preview) > 1800 else ""))
                elif not report["Error"]:
                    st.info("No selectable text was found in this PDF. It may be image-only or scanned.")
                st.divider()


pages = {
    "Scouting & Analytics": [
        st.Page(opposition_analysis_page, title="Opposition Analysis", icon="🛡️", default=True),
        st.Page(player_profiles_page, title="Player Profiles", icon="📋"),
        st.Page(recruitment_dashboard_page, title="Recruitment Dashboard", icon="🎯"),
        st.Page(scout_reports_page, title="Scout Reports (Drive)", icon="📄"),
    ]
}

st.navigation(pages, position="sidebar").run()
