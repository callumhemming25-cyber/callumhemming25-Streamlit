from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import pandas as pd

from streamlit_app import (
    _load_opposition_reports,
    _opposition_name,
    _opposition_screen,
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
        self.assertEqual(report["match_flow"], "Truro City ball-dominant with high territorial control. Tempo dictated by Kinsey.")
        self.assertEqual(report["tactical_role"], "Central CB in a 3-5-2 in possession, 5-3-2 out of possession, playing a high line.")
        self.assertNotIn("match_moments", report)
        self.assertEqual(len(report["observations"]["recommendations"]), 4)

    def test_opposition_portal_adapts_existing_sections_report(self):
        repository_root = Path(__file__).resolve().parents[1]
        reports, errors = _load_opposition_reports(
            repository_root / "01-opposition-analysis" / "data"
        )

        self.assertEqual(errors, [])
        self.assertEqual(len(reports), 1)
        report = reports[0]
        self.assertEqual(_opposition_name(report), "Truro City")
        screen1 = _opposition_screen(report, "screen1")
        self.assertEqual(len(screen1["key_threats"]), 4)
        self.assertEqual(screen1["key_threats"][0]["priority"], 1)
        self.assertIn("Nullify Right-Side Overloads", screen1["recommendations"])
        self.assertIn(
            "Single pivot (#4 Will Dean)",
            _opposition_screen(report, "screen2")["vulnerabilities"],
        )
        self.assertEqual(_opposition_screen(report, "screen3")["lineup"], [])

    def test_opposition_portal_reads_screen_format_without_conversion(self):
        report = {
            "meta": {"opposition": "Example Town"},
            "screen1": {"key_threats": [{"threat": "Right side overloads"}]},
            "screen2": {"evidenced_moments": [{"minute": "26'", "kind": "t"}]},
            "screen3": {"lineup": [{"name": "Player One", "status": "Started"}]},
        }

        self.assertEqual(_opposition_name(report), "Example Town")
        self.assertEqual(
            _opposition_screen(report, "screen1"),
            {"key_threats": [{"threat": "Right side overloads"}]},
        )
        self.assertEqual(
            _opposition_screen(report, "screen2")["evidenced_moments"][0]["minute"],
            "26'",
        )
        self.assertEqual(
            _opposition_screen(report, "screen3")["lineup"][0]["name"],
            "Player One",
        )

    def test_opposition_portal_reports_malformed_json_files(self):
        with TemporaryDirectory() as directory:
            Path(directory, "broken.json").write_text("{", encoding="utf-8")
            Path(directory, "not-an-object.json").write_text("[]", encoding="utf-8")

            reports, errors = _load_opposition_reports(Path(directory))

        self.assertEqual(reports, [])
        self.assertEqual(len(errors), 2)
        self.assertTrue(any("broken.json" in error for error in errors))
        self.assertTrue(any("not-an-object.json" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
