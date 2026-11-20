"""Tests for mtime-based auto-refresh of derived Oracle's Elixir CSVs."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from data.repository import StatsRepository


class RepositoryRefreshTests(unittest.TestCase):
    def test_skips_when_no_raw_csvs_exist(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = StatsRepository()
            self.assertFalse(repo.refresh_derived_csvs_if_stale(Path(tmp)))

    def test_skips_when_derived_csvs_are_up_to_date(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = root / "2026_LoL_esports_match_data_from_OraclesElixir.csv"
            stats = root / "pro_champion_stats.csv"
            drafts = root / "pro_drafts.csv"
            games = root / "pro_games.csv"
            raw.write_text("dummy\n")
            stats.write_text("dummy\n")
            drafts.write_text("dummy\n")
            games.write_text("dummy\n")

            os.utime(raw, (1000, 1000))
            os.utime(stats, (2000, 2000))
            os.utime(drafts, (2000, 2000))
            os.utime(games, (2000, 2000))

            repo = StatsRepository()
            with patch("ingestion.oracle_elixir.OracleElixirProcessor.load_multiple_csvs") as mock_load:
                self.assertFalse(repo.refresh_derived_csvs_if_stale(root))
                mock_load.assert_not_called()

    def test_rebuilds_when_raw_csv_is_newer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = root / "2026_LoL_esports_match_data_from_OraclesElixir.csv"
            stats = root / "pro_champion_stats.csv"
            drafts = root / "pro_drafts.csv"
            games = root / "pro_games.csv"
            raw.write_text("dummy\n")
            stats.write_text("old\n")
            drafts.write_text("old\n")
            games.write_text("old\n")

            os.utime(stats, (1000, 1000))
            os.utime(drafts, (1000, 1000))
            os.utime(games, (1000, 1000))
            os.utime(raw, (3000, 3000))

            repo = StatsRepository()
            fake_players = pd.DataFrame([{"gameid": "g1"}])
            fake_bans = pd.DataFrame([{"gameid": "g1"}])
            fake_drafts = pd.DataFrame([{"gameid": "g1", "side": "Blue"}])
            fake_summary = pd.DataFrame([{"champion": "Ahri", "patch": "16.01"}])
            fake_games = pd.DataFrame([{"gameid": "g1", "champion": "Ahri"}])

            with (
                patch(
                    "ingestion.oracle_elixir.OracleElixirProcessor.load_multiple_csvs",
                    return_value=(fake_players, fake_bans, fake_drafts),
                ) as mock_load,
                patch(
                    "ingestion.oracle_elixir.OracleElixirProcessor.champion_pro_summary",
                    return_value=fake_summary,
                ),
                patch(
                    "ingestion.oracle_elixir.OracleElixirProcessor.build_games_table",
                    return_value=fake_games,
                ),
            ):
                self.assertTrue(repo.refresh_derived_csvs_if_stale(root))
                mock_load.assert_called_once_with([str(raw)])

            self.assertIn("Ahri", stats.read_text())
            self.assertIn("g1", drafts.read_text())
            self.assertIn("Ahri", games.read_text())


if __name__ == "__main__":
    unittest.main()
