"""Unit tests for Leaguepedia bracket enrichment and preset stage formatting."""
import unittest

import pandas as pd

from api.state import AppState
from ingestion.match_brackets import format_stage_label, match_by_team_and_date


class MatchBracketsTests(unittest.TestCase):
    def test_format_stage_label_cases(self):
        self.assertEqual(
            format_stage_label("2025 Season World Championship/Main Event", "Quarterfinals", ""),
            "Quarterfinals",
        )
        self.assertEqual(
            format_stage_label("2025 Season World Championship/Main Event", "Swiss", "Round 3"),
            "Swiss · Round 3",
        )
        self.assertEqual(
            format_stage_label("LCK/2025 Season/Road to MSI", "Round 1", ""),
            "Road to MSI · Round 1",
        )
        self.assertEqual(
            format_stage_label("LPL/2025 Season/Split 2 Playoffs", "Lower Bracket Finals", ""),
            "Split 2 Playoffs · Lower Bracket Finals",
        )

    def test_match_by_team_and_date_within_tolerance(self):
        drafts = pd.DataFrame([
            {"gameid": "w1", "league": "WLDs", "date": "2025-10-31 07:15:00", "teamname": "Anyone's Legend"},
            {"gameid": "w1", "league": "WLDs", "date": "2025-10-31 07:15:00", "teamname": "T1"},
            {"gameid": "w2", "league": "WLDs", "date": "2025-10-15 07:15:00", "teamname": "Anyone's Legend"},
            {"gameid": "w2", "league": "WLDs", "date": "2025-10-15 07:15:00", "teamname": "T1"},
        ])
        schedule_rows = [
            {
                "OverviewPage": "2025 Season World Championship/Main Event",
                "Tab": "Quarterfinals",
                "Round": "",
                "Team1": "Anyones Legend",
                "Team2": "T1",
                "DateTime UTC": "2025-10-31 07:00:00",
            }
        ]
        matched = match_by_team_and_date(drafts, schedule_rows, already_matched=set(), max_hours=36.0)
        self.assertIn("w1", matched)
        self.assertEqual(matched["w1"]["stage_label"], "Quarterfinals")
        self.assertNotIn("w2", matched)

    def test_preset_index_uses_loaded_brackets(self):
        state = AppState()
        state.brackets = {"g1": "Quarterfinals"}
        row_base = {
            "gameid": "g1",
            "league": "WLDs",
            "patch": "15.20",
            "date": "2025-10-31 07:15:00",
            "split": "",
            "playoffs": 0,
            "game": 1,
            "firstPick": 1,
            "ban1": "Aatrox", "ban2": "Ahri", "ban3": "Akali", "ban4": "Alistar", "ban5": "Amumu",
            "pick1": "Ornn", "pick2": "Sejuani", "pick3": "Azir", "pick4": "Jinx", "pick5": "Rell",
            "result": 1,
        }
        blue = {**row_base, "side": "Blue", "teamname": "T1"}
        red = {**row_base, "side": "Red", "teamname": "Anyone's Legend", "result": 0, "firstPick": 0}
        state.drafts = pd.DataFrame([blue, red])
        state.drafts["_season"] = 15

        _, summaries, _ = state._build_preset_index(15)
        self.assertEqual(len(summaries), 1)
        self.assertEqual(summaries[0].stage, "Quarterfinals")
        self.assertIn("Quarterfinals", summaries[0].label)
        self.assertNotIn("2025-10-31", summaries[0].label)


if __name__ == "__main__":
    unittest.main()
