"""Unit and integration tests for Machine Learning Draft Win Probability & Empirical Matchup Engine."""
import unittest
import time
import numpy as np

from core.ml_engine import MLEngine
from core.draft_engine import DraftEngine
from core.matchup_engine import MatchupEngine


class MLEngineTests(unittest.TestCase):
    def test_artifact_is_available_and_loaded(self):
        self.assertTrue(MLEngine.is_available(), "ML draft model artifact should be loaded and ready.")

    def test_empirical_profile_retrieval(self):
        prof = MLEngine.get_empirical_profile("Jinx", "bot")
        self.assertIsNotNone(prof)
        self.assertEqual(prof["champion"], "Jinx")
        self.assertGreater(prof["games"], 50)
        self.assertIn("scaling", prof)
        self.assertIn("teamfight", prof)
        self.assertIn("avg_dpm", prof)
        self.assertGreaterEqual(prof["scaling"], 7)

        # Fiora top
        fiora = MLEngine.get_empirical_profile("Fiora", "top")
        self.assertIsNotNone(fiora)
        self.assertGreaterEqual(fiora["side_lane"], 8)
        self.assertGreater(fiora["avg_towers"], 5000)

        # Non-existent champion returns None
        fake = MLEngine.get_empirical_profile("NonExistentChamp123", "mid")
        self.assertIsNone(fake)

    def test_empirical_lane_matchup(self):
        # Test common matchup (e.g. Renekton vs K'Sante in top lane or similar)
        matchup = MLEngine.get_empirical_lane_matchup("Renekton", "K'Sante", "TOP")
        if matchup is not None:
            self.assertIn("games", matchup)
            self.assertIn("blue_winrate", matchup)
            self.assertIn("blue_mean_gd15", matchup)
            self.assertIn("favored_side", matchup)

    def test_empirical_synergy(self):
        # Test common duo (e.g. Orianna + Jarvan IV or Jinx + Lulu)
        syn = MLEngine.get_empirical_synergy("Jinx", "Lulu")
        if syn is not None:
            self.assertGreaterEqual(syn["games"], 5)
            self.assertIn("winrate", syn)
            self.assertIn("wr_lift", syn)

    def test_predict_draft_inference_speed_and_structure(self):
        blue_map = {"TOP": "Ornn", "JG": "Sejuani", "MID": "Orianna", "ADC": "Jinx", "SUP": "Rell"}
        red_map = {"TOP": "Fiora", "JG": "Nidalee", "MID": "Zoe", "ADC": "Ezreal", "SUP": "Karma"}

        # Warm-up pass to load any lazy module artifacts
        _ = MLEngine.predict_draft(blue_map, red_map)

        t0 = time.perf_counter()
        pred = MLEngine.predict_draft(blue_map, red_map)
        elapsed_ms = (time.perf_counter() - t0) * 1000

        self.assertIsNotNone(pred)
        self.assertLess(elapsed_ms, 80.0, f"Inference took {elapsed_ms:.2f}ms, expected < 80ms")
        self.assertEqual(pred["blue_win_prob"] + pred["red_win_prob"], 100)
        self.assertIn("attributions", pred)
        self.assertIn("role_fitness", pred["attributions"])
        self.assertIn("lane_matchups", pred["attributions"])
        self.assertIn("early_tempo", pred["attributions"])
        self.assertIn("late_scaling", pred["attributions"])

    def test_troll_draft_role_rearrangement_penalizes_ml_win_probability(self):
        red_map = {"TOP": "Fiora", "JG": "Nidalee", "MID": "Zoe", "ADC": "Ezreal", "SUP": "Karma"}

        # Optimal Blue assignment
        blue_opt = {"TOP": "Ornn", "JG": "Sejuani", "MID": "Orianna", "ADC": "Jinx", "SUP": "Rell"}
        pred_opt = MLEngine.predict_draft(blue_opt, red_map)

        # Troll Blue assignment (Orianna Top, Jinx Jungle, Rell Mid, Sejuani ADC, Ornn Support)
        blue_troll = {"TOP": "Orianna", "JG": "Jinx", "MID": "Rell", "ADC": "Sejuani", "SUP": "Ornn"}
        pred_troll = MLEngine.predict_draft(blue_troll, red_map)

        # ML model should drop Blue's win probability and heavily penalize role fitness
        self.assertLess(pred_troll["blue_win_prob"], pred_opt["blue_win_prob"])
        self.assertLess(pred_troll["attributions"]["role_fitness"], -0.40)
        self.assertGreaterEqual(pred_troll["red_win_prob"], 60)

    def test_draft_engine_integration_returns_ml_insights(self):
        blue_picks = ["Ornn", "Sejuani", "Orianna", "Jinx", "Rell"]
        red_picks = ["Fiora", "Nidalee", "Zoe", "Ezreal", "Karma"]

        res = DraftEngine.analyze_completed_draft(blue_picks, red_picks)
        self.assertTrue(res["ml_available"])
        self.assertIn("role_fitness", res["ml_attributions"])
        self.assertEqual(res["blue_win_prob"] + res["red_win_prob"], 100)

    def test_matchup_engine_enriches_all_champions_with_empirical_telemetry(self):
        # Test champion outside static CHAMPION_EXTENDED_PROFILES (e.g. Sivir, Smolder, or Braum)
        prof = MatchupEngine.get_extended_profile("Sivir", {"Sivir": ("bot",)})
        self.assertIsNotNone(prof)
        self.assertIn("early_game", prof)
        self.assertIn("scaling", prof)
        self.assertIn("lane_prio", prof)

    def test_empirical_top_counters_and_synergies(self):
        counters = MLEngine.get_top_counters("Aatrox", min_games=5, top_n=3)
        self.assertIsInstance(counters, list)
        self.assertGreater(len(counters), 0)
        self.assertIn("opponent", counters[0])
        self.assertIn("opponent_winrate", counters[0])
        self.assertIn("opponent_gd15", counters[0])

        synergies = MLEngine.get_top_synergies("Aatrox", min_games=10, top_n=3)
        self.assertIsInstance(synergies, list)
        self.assertGreater(len(synergies), 0)
        self.assertIn("teammate", synergies[0])
        self.assertIn("wr_lift", synergies[0])
        self.assertIn("winrate", synergies[0])


if __name__ == "__main__":
    unittest.main()
