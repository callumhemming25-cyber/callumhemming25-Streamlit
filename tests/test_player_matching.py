from pathlib import Path
import unittest

import pandas as pd

from streamlit_app import (
    _names_in_text,
    _player_summary_metrics,
    identify_pdf_players,
    load_json_reports,
)


class PlayerMatchingTests(unittest.TestCase):
    def test_names_in_text_handles_separators_and_punctuation(self):
        names = ["John Smith", "Liam O'Connor"]

        self.assertEqual(_names_in_text("john_smith_scout_report.pdf", names), ["John Smith"])
        self.assertEqual(_names_in_text("Scout report Liam OConnor", names), ["Liam O'Connor"])
        self.assertEqual(_names_in_text("Scout report John Smith", ["John"]), ["John"])

    def test_names_in_text_handles_surname_first_sheet_names(self):
        self.assertEqual(
            _names_in_text("Liam Connor scout report", ["Connor, Liam"]),
            ["Connor, Liam"],
        )

    def test_identify_pdf_players_cleans_filename_fallback(self):
        pdf_df = pd.DataFrame(
            {
                "File Name": ["Player report for Alex Jones.pdf", "Alex_Jones_scouting_report.pdf"],
                "Text": ["", ""],
            }
        )

        identified, name_column = identify_pdf_players(
            pdf_df,
            pd.DataFrame({"Player Name": ["Jamie Smith"]}),
        )

        self.assertEqual(name_column, "Player Name")
        self.assertEqual(identified["Player"].tolist(), ["Alex Jones", "Alex Jones"])

    def test_local_json_reports_are_filtered_by_report_type(self):
        repository_root = Path(__file__).resolve().parents[1]

        players = load_json_reports(repository_root / "02-player-profiles" / "data", "player")
        opposition = load_json_reports(repository_root / "01-opposition-analysis" / "data", "opposition")

        self.assertEqual([report["meta"]["title"] for report in players], ["Max Kinsey"])
        self.assertEqual([report["meta"]["title"] for report in opposition], ["Truro City"])

    def test_player_summary_metrics_match_report_schema(self):
        self.assertEqual(
            _player_summary_metrics({"summary_tag": "SIGN (8/10 | Avg 7.6/10)"}),
            ("8/10", "7.6/10", "SIGN"),
        )

    def test_player_report_includes_overview_ratings_moments_and_observations(self):
        repository_root = Path(__file__).resolve().parents[1]
        report = load_json_reports(repository_root / "02-player-profiles" / "data", "player")[0]

        self.assertEqual(report["meta"]["verdict"], "SIGN / SHORTLIST")
        self.assertEqual(report["profile"]["height"], "184cm")
        self.assertEqual(report["ratings"]["attributes"]["Pace"]["score"], 6)
        self.assertEqual(report["match_moments"]["events"]["36"]["tag"], "Long Passing")
        self.assertEqual(len(report["observations"]["recommendations"]), 4)


if __name__ == "__main__":
    unittest.main()
