"""Unit tests for champion detail recent_games filtering and sorting."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from api.state import AppState
from data.repository import StatsRepository


class SelectRecentGamesTests(unittest.TestCase):
    def test_returns_newest_rows_within_season_league_and_ignores_others(self):
        games = pd.DataFrame([
            {
                "date": "2026-01-10 12:00:00",
                "league": "LCK",
                "patch": "16.01",
                "gameid": "g1",
                "side": "Blue",
                "teamname": "T1",
                "playername": "Faker",
                "position": "mid",
                "champion": "Azir",
                "opponent_team": "GEN",
                "result": 1,
                "kills": 4,
                "deaths": 1,
                "assists": 7,
            },
            {
                "date": "2026-03-20 14:00:00",
                "league": "LCK",
                "patch": "16.05",
                "gameid": "g2",
                "side": "Red",
                "teamname": "GEN",
                "playername": "Chovy",
                "position": "mid",
                "champion": "Azir",
                "opponent_team": "HLE",
                "result": 1,
                "kills": 6,
                "deaths": 0,
                "assists": 5,
            },
            {
                "date": "2026-04-01 16:00:00",
                "league": "LPL",
                "patch": "16.06",
                "gameid": "g3",
                "side": "Blue",
                "teamname": "BLG",
                "playername": "Knight",
                "position": "mid",
                "champion": "Azir",
                "opponent_team": "TES",
                "result": 0,
                "kills": 2,
                "deaths": 3,
                "assists": 4,
            },
            {
                "date": "2025-08-15 12:00:00",
                "league": "LCK",
                "patch": "15.16",
                "gameid": "g4",
                "side": "Blue",
                "teamname": "T1",
                "playername": "Faker",
                "position": "mid",
                "champion": "Azir",
                "opponent_team": "DK",
                "result": 1,
                "kills": 3,
                "deaths": 2,
                "assists": 8,
            },
            {
                "date": "2026-04-05 18:00:00",
                "league": "LCK",
                "patch": "16.06",
                "gameid": "g5",
                "side": "Blue",
                "teamname": "T1",
                "playername": "Faker",
                "position": "mid",
                "champion": "Orianna",
                "opponent_team": "KT",
                "result": 1,
                "kills": 5,
                "deaths": 1,
                "assists": 9,
            },
        ])

        res = AppState.select_recent_games(
            champion="Azir",
            season=16,
            league="LCK",
            patch="All Patches",
            games_df=games,
            limit=8,
        )

        self.assertEqual(len(res), 2)
        # Newest first: 2026-03-20 (Chovy) before 2026-01-10 (Faker)
        self.assertEqual(res[0].date, "2026-03-20")
        self.assertEqual(res[0].playername, "Chovy")
        self.assertEqual(res[0].opponent_team, "HLE")
        self.assertEqual(res[1].date, "2026-01-10")
        self.assertEqual(res[1].playername, "Faker")
        # LPL, Season 15, and Orianna must all be excluded
        self.assertTrue(all(g.league == "LCK" for g in res))

    def test_load_games_does_not_cache_missing_file_as_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = StatsRepository()
            with patch("data.repository.ROOT_DIR", root):
                first = repo.load_games("pro_games.csv")
                self.assertTrue(first.empty)

                games_csv = root / "pro_games.csv"
                games_csv.write_text(
                    "date,league,patch,gameid,side,teamname,playername,position,champion,opponent_team,result,kills,deaths,assists\n"
                    "2026-01-10 12:00:00,LCK,16.01,g1,Blue,T1,Faker,mid,Azir,GEN,1,4,1,7\n"
                )
                second = repo.load_games("pro_games.csv")
                self.assertEqual(len(second), 1)
                self.assertEqual(second.iloc[0]["champion"], "Azir")
                self.assertEqual(second.iloc[0]["patch"], "16.01")


if __name__ == "__main__":
    unittest.main()
