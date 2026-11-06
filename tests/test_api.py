"""Tests for FastAPI backend endpoints."""
import unittest
from fastapi.testclient import TestClient
from api.main import app


class APITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Use TestClient with lifespan context manager so app_state.initialize() executes
        cls.client = TestClient(app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)

    def test_health_endpoint(self):
        resp = self.client.get("/api/v1/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "ok")
        self.assertGreater(data["pro_stats_rows"], 0)
        self.assertGreater(data["champions_count"], 100)

    def test_filters_endpoint(self):
        resp = self.client.get("/api/v1/filters")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("seasons", data)
        self.assertIn("leagues", data)
        self.assertIn("patches", data)
        self.assertIn("champions", data)

        # Verify Season 16 and Season 15 exist
        season_ids = [s["id"] for s in data["seasons"]]
        self.assertIn(16, season_ids)
        self.assertIn(15, season_ids)

        # Verify Season 16 patches include 16.05, 16.12, 16.13, 16.18, 16.19, 16.20
        s16_patches = data["patches"].get("16", [])
        self.assertIn("All Patches", s16_patches)
        for p in ["16.05", "16.12", "16.13", "16.18", "16.19", "16.20"]:
            self.assertIn(p, s16_patches, f"Patch {p} must be present in Season 16 patches")

    def test_meta_bento_endpoint(self):
        resp = self.client.get("/api/v1/meta?season=16&league=All+Major&patch=All+Patches")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["season"], 16)
        self.assertEqual(len(data["roles"]), 5)  # TOP, JG, MID, ADC, SUP
        for col in data["roles"]:
            self.assertGreaterEqual(len(col["champions"]), 5)
            first = col["champions"][0]
            self.assertIn("champion", first)
            self.assertIn("icon_url", first)
            self.assertIn("presence", first)
            self.assertIn("winrate", first)

    def test_meta_champion_detail_endpoint(self):
        resp = self.client.get("/api/v1/meta/Aatrox?season=16&league=All+Major&patch=All+Patches")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["champion"], "Aatrox")
        self.assertIn("icon_url", data)
        self.assertIn("kpi", data)
        self.assertIn("tactical_drivers", data)
        self.assertIn("counters", data)
        self.assertIn("patch_notes", data)

    def test_draft_evaluate_endpoint(self):
        payload = {
            "season": 16,
            "league": "All Major",
            "patch": "All Patches",
            "first_side": "Blue",
            "blue": {"pick1": "Aatrox", "pick2": "Ahri"},
            "red": {"pick1": "Renekton", "pick2": "Sylas"},
        }
        resp = self.client.post("/api/v1/draft/evaluate", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("current_turn", data)
        self.assertIn("win_probability", data)
        self.assertIn("recommendations", data)
        self.assertIn("blue_roles", data)
        self.assertIn("red_roles", data)
        self.assertFalse(data["is_complete"])

    def test_draft_evaluate_completed_draft(self):
        payload = {
            "season": 16,
            "league": "All Major",
            "patch": "All Patches",
            "first_side": "Blue",
            "blue": {
                "ban1": "Ashe", "ban2": "Varus", "ban3": "Kalista", "ban4": "Jinx", "ban5": "Caitlyn",
                "pick1": "Aatrox", "pick2": "Sejuani", "pick3": "Ahri", "pick4": "Ezreal", "pick5": "Leona",
            },
            "red": {
                "ban1": "Lucian", "ban2": "Kai'Sa", "ban3": "Xayah", "ban4": "Aphelios", "ban5": "Ziggs",
                "pick1": "Renekton", "pick2": "Maokai", "pick3": "Sylas", "pick4": "Jhin", "pick5": "Nautilus",
            },
        }
        resp = self.client.post("/api/v1/draft/evaluate", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["is_complete"])
        self.assertIsNotNone(data["verdict"])
        self.assertIsNotNone(data["relationships"])
        self.assertTrue(data["win_probability"]["is_calibrated_ml"])

    def test_scout_champion_endpoint(self):
        resp = self.client.get("/api/v1/scout/Aatrox?season=16")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["champion"], "Aatrox")
        self.assertIn("ratings_10_axis", data)
        self.assertIn("top_counters", data)
        self.assertIn("top_synergies", data)
        self.assertIn("patch_trend", data)
        self.assertEqual(len(data["ratings_10_axis"]), 10)

    def test_leaderboard_endpoint(self):
        resp = self.client.get("/api/v1/leaderboard?season=16&patch=All&role=ALL&limit=20")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["total_count"], 20)
        self.assertEqual(len(data["rows"]), 20)
        first_row = data["rows"][0]
        self.assertIn("champion", first_row)
        self.assertIn("presence", first_row)
        self.assertIn("winrate", first_row)

    def test_draft_presets_endpoint(self):
        resp = self.client.get("/api/v1/draft/presets?season=16")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["season"], 16)
        self.assertGreater(len(data["presets"]), 0)
        first_preset = data["presets"][0]
        self.assertIn("game_id", first_preset)
        self.assertIn("label", first_preset)
        self.assertIn("Game", first_preset["label"])
        self.assertIn("tournament_category", first_preset)
        self.assertIn("blue_team", first_preset)
        self.assertIn("red_team", first_preset)
        self.assertIn("blue", first_preset)
        self.assertIn("red", first_preset)
        self.assertEqual(len([k for k in first_preset["blue"] if k.startswith("pick")]), 5)
        self.assertEqual(len([k for k in first_preset["red"] if k.startswith("pick")]), 5)

    def test_draft_role_swap_updates_win_probability(self):
        # Optimal roles
        optimal_payload = {
            "season": 16,
            "league": "All Major",
            "patch": "All Patches",
            "first_side": "Blue",
            "blue": {
                "pick1": "Ornn", "pick2": "Sejuani", "pick3": "Orianna", "pick4": "Jinx", "pick5": "Rell",
            },
            "red": {
                "pick1": "Fiora", "pick2": "Nidalee", "pick3": "Zoe", "pick4": "Ezreal", "pick5": "Karma",
            },
            "blue_role_order": ["TOP", "JG", "MID", "ADC", "SUP"],
            "red_role_order": ["TOP", "JG", "MID", "ADC", "SUP"],
        }
        res_opt = self.client.post("/api/v1/draft/evaluate", json=optimal_payload).json()
        self.assertIn("blue_win_prob", res_opt["win_probability"])

        # Troll swapped roles: Jinx (ADC) placed in Jungle, Sejuani in ADC
        troll_payload = dict(optimal_payload)
        troll_payload["blue_role_order"] = ["TOP", "ADC", "MID", "JG", "SUP"]  # Jinx in JG (slot 2), Sejuani in ADC (slot 4)
        res_troll = self.client.post("/api/v1/draft/evaluate", json=troll_payload).json()

        # Win probability and verdict must penalize Blue heavily
        self.assertLess(res_troll["win_probability"]["blue_win_prob"], res_opt["win_probability"]["blue_win_prob"])
        # Off-role penalty is at least 5% (0.05)
        self.assertGreaterEqual(
            res_opt["win_probability"]["blue_win_prob"] - res_troll["win_probability"]["blue_win_prob"],
            0.05,
        )

    def test_static_spa_serving(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/html", resp.headers.get("content-type", ""))
        self.assertIn("LoL Pro Intelligence", resp.text)


if __name__ == "__main__":
    unittest.main()
