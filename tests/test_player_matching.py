import pandas as pd
import unittest

from streamlit_app import _names_in_text, identify_pdf_players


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


if __name__ == "__main__":
    unittest.main()
