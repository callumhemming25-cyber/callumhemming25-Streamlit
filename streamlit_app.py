"""Football analytics portfolio with JSON report pages and Google Drive scouting.

Run locally with: streamlit run streamlit_app.py
"""

import html
import json
import re
import unicodedata
from pathlib import Path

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


PLAYER_REPORTS = Path(__file__).resolve().parent / "02-player-profiles" / "data"
OPPOSITION_REPORTS = Path(__file__).resolve().parent / "01-opposition-analysis" / "data"


def load_json_reports(folder_path: Path, expected_type: str) -> list[dict]:
    """Load local reports filtered by their report_type field."""
    if not folder_path.exists():
        return []

    reports = []
    for path in sorted(folder_path.glob("*.json")):
        report = json.loads(path.read_text(encoding="utf-8"))
        if report.get("report_type") == expected_type:
            reports.append(report)
    return reports


def render_report_sections(report: dict) -> None:
    for section in report.get("sections", []):
        with st.expander(section.get("title", "Report section"), expanded=True):
            for item in section.get("items", []):
                st.markdown(f"* {item}")


@st.cache_data
def load_scouting_data() -> pd.DataFrame:
    """Provide the existing sample shortlist for the recruitment dashboard."""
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


def _player_summary_metrics(meta: dict) -> tuple[str, str, str]:
    summary = str(meta.get("summary_tag", ""))
    ratings = re.findall(r"(\d+(?:\.\d+)?)\s*/\s*10", summary)
    verdict = summary.split("(", maxsplit=1)[0].strip() or meta.get("verdict", "—")
    overall = f"{ratings[0]}/10" if ratings else meta.get("overall_grade", "—")
    average = f"{ratings[1]}/10" if len(ratings) > 1 else meta.get("average_rating", "—")
    return overall, average, verdict


def _player_radar_figure(attributes: dict, groups: list[str] | None = None) -> go.Figure:
    items = [
        (name, value)
        for name, value in attributes.items()
        if groups is None or any(group in value.get("groups", []) for group in groups)
    ]
    labels = [name for name, _ in items]
    values = [item["score"] for _, item in items]
    figure = go.Figure(
        go.Scatterpolar(
            r=values + values[:1],
            theta=labels + labels[:1],
            fill="toself",
            line={"color": "#8ce1d3", "width": 3},
            fillcolor="rgba(109, 185, 171, 0.25)",
            marker={"size": 8, "color": "#8ce1d3"},
            hovertemplate="%{theta}: %{r}/10<extra></extra>",
        )
    )
    figure.update_layout(
        polar={
            "bgcolor": "rgba(0,0,0,0)",
            "radialaxis": {
                "range": [0, 10],
                "tickvals": [2, 4, 6, 8, 10],
                "gridcolor": "#2a4a70",
                "linecolor": "#2a4a70",
                "tickfont": {"color": "#c9d0d2", "size": 10},
            },
            "angularaxis": {
                "gridcolor": "#2a4a70",
                "linecolor": "#2a4a70",
                "tickfont": {"color": "#eff2f2", "size": 12},
            },
        },
        paper_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        height=420,
        margin={"l": 55, "r": 55, "t": 20, "b": 20},
    )
    return figure


def _render_player_overview(report: dict) -> None:
    meta = report.get("meta", {})
    profile = report.get("profile", {})
    ratings = report.get("ratings", {})
    name = html.escape(str(meta.get("title", "Player Report")).upper())
    position = html.escape(str(profile.get("position", meta.get("position_or_formation", ""))).upper())
    club = html.escape(str(meta.get("club", "")))
    verdict = html.escape(str(meta.get("verdict", meta.get("summary_tag", "—"))))
    overall = html.escape(str(meta.get("overall_grade", "—")))
    st.markdown(
        f'<div class="player-report-eyebrow">National League Scouting Project</div>'
        f'<div class="player-report-heading">{name}</div>'
        f'<span class="player-report-badge">{position}</span>'
        f'<span class="player-report-badge">{club}</span>'
        f'<div class="player-report-verdict">{verdict}</div>'
        f'<div class="player-report-score"><strong>{overall}</strong><span> / 10</span>'
        f'<small>OVERALL</small></div>',
        unsafe_allow_html=True,
    )

    details = [
        ("Date of birth", profile.get("dob", "")),
        ("Nationality", profile.get("nationality", "")),
        ("Height", profile.get("height", "")),
        ("Weight", profile.get("weight", "")),
        ("Report date", meta.get("date", "")),
        ("Scout", meta.get("scout", "")),
        ("Competition", meta.get("competition", "")),
        ("Opponent", meta.get("opponent", "")),
        ("Conditions", profile.get("conditions", "")),
    ]
    columns = st.columns(3)
    for index, (label, value) in enumerate(details):
        if value:
            columns[index % len(columns)].markdown(f"**{label}:** {value}")

    st.divider()
    left, right = st.columns([1.1, 1])
    with left:
        st.subheader("Attribute radar")
        if ratings.get("attributes"):
            st.plotly_chart(
                _player_radar_figure(ratings["attributes"]),
                use_container_width=True,
                key="player_overview_radar",
            )
        else:
            st.info("No attribute ratings are available in this report.")
    with right:
        st.subheader("Overall assessment")
        assessments = ratings.get("assessment", {})
        assessment_columns = st.columns(2)
        for index, (category, item) in enumerate(assessments.items()):
            score = item.get("score", "—")
            with assessment_columns[index % len(assessment_columns)]:
                st.metric(category, f"{score}/10")
                st.progress(max(0.0, min(float(score) / 10, 1.0)) if isinstance(score, (int, float)) else 0.0)
                st.caption(item.get("note", ""))
        if ratings.get("summary"):
            st.write(ratings["summary"])
        if ratings.get("assessment_note"):
            st.caption(ratings["assessment_note"])


def _render_player_ratings(report: dict) -> None:
    ratings = report.get("ratings", {})
    attributes = ratings.get("attributes", {})
    kpis = ratings.get("kpis", {})
    if kpis:
        columns = st.columns(min(len(kpis), 6))
        for index, (label, score) in enumerate(kpis.items()):
            columns[index % len(columns)].metric(label, f"{score}/10")

    if attributes:
        selected_group = st.selectbox(
            "Sort / filter attributes",
            ["Default", "In Possession", "Out of Possession", "Physical & Mental"],
            key="player_ratings_filter",
        )
        group_map = {
            "Default": None,
            "In Possession": ["ip"],
            "Out of Possession": ["op"],
            "Physical & Mental": ["pm"],
        }
        left, right = st.columns([1.2, 1])
        with left:
            st.plotly_chart(
                _player_radar_figure(attributes, group_map[selected_group]),
                use_container_width=True,
                key="player_ratings_radar",
            )
        with right:
            scores = [
                {"Attribute": name, "Score (/10)": item.get("score", 0)}
                for name, item in attributes.items()
            ]
            st.dataframe(
                pd.DataFrame(scores).sort_values("Score (/10)", ascending=False),
                use_container_width=True,
                hide_index=True,
            )

    categories = ratings.get("assessment", {})
    if categories:
        st.subheader("Category assessment")
        st.dataframe(
            pd.DataFrame(
                [
                    {"Category": name, "Score (/10)": item.get("score"), "Notes": item.get("note", "")}
                    for name, item in categories.items()
                ]
            ),
            use_container_width=True,
            hide_index=True,
        )

    for title, items, class_name in (
        ("Top strengths", ratings.get("strengths", []), "report-strength"),
        ("Areas to develop", ratings.get("development_areas", []), "report-development"),
    ):
        if items:
            st.subheader(title)
            for item in items:
                st.markdown(f'<div class="{class_name}">{html.escape(str(item))}</div>', unsafe_allow_html=True)


def _render_player_moments(report: dict) -> None:
    moments = report.get("match_moments", {})
    if moments.get("match_flow"):
        st.info(moments["match_flow"])
    if moments.get("tactical_role"):
        st.caption(moments["tactical_role"])

    events = moments.get("events", {})
    if not events:
        st.info("No match moments are available in this report.")
        return

    minutes = sorted(int(minute) for minute in events)
    default_minute = 36 if 36 in minutes else minutes[0]
    report_key = re.sub(
        r"[^a-zA-Z0-9_-]+",
        "_",
        str(report.get("meta", {}).get("title", "report")),
    )
    selected_minute = st.select_slider(
        "Pick a match minute",
        options=minutes,
        value=default_minute,
        format_func=lambda minute: f"{minute}'",
        key=f"player_match_minute_{report_key}",
    )

    figure = go.Figure()
    figure.add_shape(
        type="line",
        x0=0,
        x1=max(91, minutes[-1]),
        y0=0,
        y1=0,
        line={"color": "#2a4a70", "width": 3},
    )
    for kind, color, label, y_value in (
        ("strength", "#8ce1d3", "Key strength", 0.3),
        ("development", "#e07fa3", "Development area", -0.3),
    ):
        matching = [
            minute
            for minute in minutes
            if events[str(minute)].get("type") == kind
        ]
        if matching:
            figure.add_trace(
                go.Scatter(
                    x=matching,
                    y=[y_value] * len(matching),
                    mode="markers+text",
                    text=[f"{minute}'" for minute in matching],
                    textposition="top center",
                    name=label,
                    marker={
                        "size": [20 if minute == selected_minute else 14 for minute in matching],
                        "color": color,
                    },
                    customdata=matching,
                    hovertemplate="%{customdata}'<extra></extra>",
                )
            )
    figure.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=260,
        xaxis={
            "range": [-2, max(93, minutes[-1] + 2)],
            "tickvals": [0, 22, 45, 68, 90],
            "ticksuffix": "'",
            "color": "#c9d0d2",
            "gridcolor": "#2a4a70",
        },
        yaxis={"visible": False, "range": [-0.8, 0.8]},
        legend={"orientation": "h", "y": 1.15, "font": {"color": "#c9d0d2"}},
        margin={"l": 10, "r": 10, "t": 35, "b": 10},
    )
    st.plotly_chart(figure, use_container_width=True, key="player_match_timeline")

    event = events[str(selected_minute)]
    kind = event.get("type", "strength")
    label = "Key strength" if kind == "strength" else "Development area"
    tag = f" · {event['tag']}" if event.get("tag") else ""
    st.markdown(f"**{selected_minute}' · {label}{tag}**")
    st.write(event.get("note", ""))


def _render_player_observations(report: dict) -> None:
    observations = report.get("observations", {})
    tabs = st.tabs(["Key strengths", "Areas to improve", "Development recommendations"])
    tab_data = (
        (tabs[0], observations.get("strengths", [])),
        (tabs[1], observations.get("areas_to_improve", [])),
        (tabs[2], observations.get("recommendations", [])),
    )
    for tab, items in tab_data:
        with tab:
            if not items:
                st.info("No observations are available in this section.")
                continue
            for item in items:
                title = item.get("title", "Observation")
                tag = item.get("tag", "")
                with st.expander(f"{title}  |  {tag}" if tag else title):
                    st.markdown(item.get("body", ""))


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
    reports = load_json_reports(OPPOSITION_REPORTS, "opposition")
    if not reports:
        st.info("No opposition JSON reports found in `01-opposition-analysis/data/`.")
        return

    selected = st.sidebar.selectbox(
        "Select Opposition Report",
        reports,
        format_func=lambda report: (
            f"{report.get('meta', {}).get('title', 'Untitled')} "
            f"({report.get('meta', {}).get('date', '')})"
        ),
    )
    meta = selected.get("meta", {})
    formation = meta.get("position_or_formation") or meta.get("formation", "")
    fixture = meta.get("age_or_score") or meta.get("fixture", "")
    st.caption(
        f"{fixture} | {meta.get('date', '')} | {meta.get('competition', '')} | "
        f"Formation: {formation}"
    )
    render_report_sections(selected)


def player_profiles_page() -> None:
    st.title("📋 Player Profiles")
    reports = load_json_reports(PLAYER_REPORTS, "player")
    if not reports:
        st.info("No player JSON reports found in `02-player-profiles/data/`.")
        return

    selected = st.sidebar.selectbox(
        "Select Player Report",
        reports,
        format_func=lambda report: (
            f"{report.get('meta', {}).get('title', 'Untitled')} "
            f"({report.get('meta', {}).get('club', 'Unknown club')})"
        ),
    )
    meta = selected.get("meta", {})
    st.markdown(
        """
        <style>
        .player-report-eyebrow {color:#8ce1d3;letter-spacing:.14em;text-transform:uppercase;font-size:.8rem;font-weight:700}
        .player-report-heading {font-size:2.8rem;font-weight:800;line-height:1.1;margin:.5rem 0}
        .player-report-badge {display:inline-block;border:1px solid #2a4a70;background:#0c2340;border-radius:999px;padding:4px 14px;margin:0 8px 8px 0;font-size:.8rem}
        .player-report-verdict {display:inline-block;background:rgba(109,185,171,.16);color:#8ce1d3;border:1px solid #6db9ab;border-radius:999px;padding:10px 18px;font-weight:800;letter-spacing:.08em;margin:10px 12px 10px 0}
        .player-report-score {display:inline-block;background:#0c2340;border:1px solid #6db9ab;border-radius:14px;padding:8px 20px;text-align:center}
        .player-report-score strong {font-size:2rem;color:#8ce1d3}
        .player-report-score small {display:block;color:#c9d0d2;letter-spacing:.12em}
        .report-strength {background:rgba(109,185,171,.12);border:1px solid rgba(109,185,171,.5);color:#8ce1d3;border-radius:10px;padding:10px 14px;margin:8px 0}
        .report-development {background:rgba(224,127,163,.12);border:1px solid rgba(224,127,163,.5);color:#e07fa3;border-radius:10px;padding:10px 14px;margin:8px 0}
        </style>
        """,
        unsafe_allow_html=True,
    )
    section = st.radio(
        "Player report section",
        ["Overview", "Ratings", "Match Moments", "Scout Observations"],
        horizontal=True,
        label_visibility="collapsed",
        key="player_report_section",
    )
    st.divider()
    if section == "Overview":
        _render_player_overview(selected)
    elif section == "Ratings":
        _render_player_ratings(selected)
    elif section == "Match Moments":
        _render_player_moments(selected)
    else:
        _render_player_observations(selected)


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
