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
            # Verify full champion list per role (30+ champions per role)
            self.assertGreater(len(col["champions"]), 20)
            first = col["champions"][0]
            self.assertIn("champion", first)
            self.assertIn("icon_url", first)
            self.assertIn("presence", first)
            self.assertIn("winrate", first)
            self.assertIn("wins", first)
            self.assertIn("losses", first)

        # Single patch query with unplayed champions displaying 0% 0W-0L
        resp_p = self.client.get("/api/v1/meta?season=16&league=LCK&patch=16.05")
        self.assertEqual(resp_p.status_code, 200)
        data_p = resp_p.json()
        jg_col = next(c for c in data_p["roles"] if c["role_key"] == "jng")
        # There must be unplayed champions with 0 games, 0 wins, 0 losses
        unplayed = [c for c in jg_col["champions"] if c["games"] == 0]
        self.assertGreater(len(unplayed), 0)
        first_unplayed = unplayed[0]
        self.assertEqual(first_unplayed["wins"], 0)
        self.assertEqual(first_unplayed["losses"], 0)
        self.assertEqual(first_unplayed["winrate"], 0.0)
        self.assertEqual(first_unplayed["presence"], 0.0)

    def test_meta_champion_detail_endpoint(self):
        resp = self.client.get("/api/v1/meta/Aatrox?season=16&league=All+Major&patch=All+Patches")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["champion"], "Aatrox")
        self.assertIn("icon_url", data)
        self.assertIn("kpi", data)
        self.assertIn("wins", data["kpi"])
        self.assertIn("losses", data["kpi"])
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

    def test_draft_evaluate_excludes_fearless_locked(self):
        base_payload = {
            "season": 16,
            "league": "All Major",
            "patch": "All Patches",
            "first_side": "Blue",
            "blue": {},
            "red": {},
        }
        resp1 = self.client.post("/api/v1/draft/evaluate", json=base_payload)
        self.assertEqual(resp1.status_code, 200)
        recs1 = [r["champion"] for r in resp1.json()["recommendations"]]
        self.assertTrue(len(recs1) > 0)

        locked_payload = {**base_payload, "fearless_locked": recs1[:5]}
        resp2 = self.client.post("/api/v1/draft/evaluate", json=locked_payload)
        self.assertEqual(resp2.status_code, 200)
        recs2 = [r["champion"] for r in resp2.json()["recommendations"]]
        self.assertTrue(len(recs2) > 0)
        self.assertTrue(set(recs1[:5]).isdisjoint(set(recs2)))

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

        # Verify exact query format sent by LeaderboardView.tsx (All Patches & mixed-case All)
        resp_all_patches = self.client.get("/api/v1/leaderboard?season=16&patch=All+Patches&role=All")
        self.assertEqual(resp_all_patches.status_code, 200)
        self.assertGreater(resp_all_patches.json()["total_count"], 0)

        # Verify role-filtered requests (JUNGLE / SUPPORT)
        resp_jg = self.client.get("/api/v1/leaderboard?season=16&patch=All+Patches&role=JUNGLE")
        self.assertEqual(resp_jg.status_code, 200)
        self.assertGreater(resp_jg.json()["total_count"], 0)

        resp_sup = self.client.get("/api/v1/leaderboard?season=16&patch=All+Patches&role=SUPPORT")
        self.assertEqual(resp_sup.status_code, 200)
        self.assertGreater(resp_sup.json()["total_count"], 0)

    def test_draft_presets_endpoint(self):
        resp = self.client.get("/api/v1/draft/presets?season=16")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["season"], 16)
        self.assertGreater(len(data["presets"]), 0)
        self.assertLessEqual(len(data["presets"]), 100)
        self.assertGreater(data["total_count"], 100)
        first_preset = data["presets"][0]
        self.assertIn("game_id", first_preset)
        self.assertIn("label", first_preset)
        self.assertIn("Game", first_preset["label"])
        self.assertIn("tournament_category", first_preset)
        self.assertIn("blue_team", first_preset)
        self.assertIn("red_team", first_preset)
        self.assertNotIn("blue", first_preset)
        self.assertNotIn("red", first_preset)

        page2_resp = self.client.get("/api/v1/draft/presets?season=16&offset=100&limit=100")
        self.assertEqual(page2_resp.status_code, 200)
        page2 = page2_resp.json()
        self.assertEqual(page2["total_count"], data["total_count"])
        self.assertGreater(len(page2["presets"]), 0)
        self.assertLessEqual(len(page2["presets"]), 100)
        first_page_ids = {p["game_id"] for p in data["presets"]}
        second_page_ids = {p["game_id"] for p in page2["presets"]}
        self.assertTrue(first_page_ids.isdisjoint(second_page_ids))

    def test_draft_preset_detail_endpoint(self):
        list_resp = self.client.get("/api/v1/draft/presets?season=16")
        self.assertEqual(list_resp.status_code, 200)
        game_id = list_resp.json()["presets"][0]["game_id"]

        detail_resp = self.client.get(f"/api/v1/draft/presets/{game_id}")
        self.assertEqual(detail_resp.status_code, 200)
        detail = detail_resp.json()
        self.assertEqual(detail["game_id"], game_id)
        self.assertEqual(len([k for k in detail["blue"] if k.startswith("pick")]), 5)
        self.assertEqual(len([k for k in detail["red"] if k.startswith("pick")]), 5)

        missing_resp = self.client.get("/api/v1/draft/presets/nonexistent-game-id-999")
        self.assertEqual(missing_resp.status_code, 404)

    def test_draft_preset_detail_includes_earlier_fearless_picks(self):
        g3_list = self.client.get("/api/v1/draft/presets?season=16&q=Game+3&limit=20")
        self.assertEqual(g3_list.status_code, 200)
        g3_presets = g3_list.json()["presets"]
        self.assertGreater(len(g3_presets), 0)

        found = None
        for item in g3_presets:
            detail_resp = self.client.get(f"/api/v1/draft/presets/{item['game_id']}")
            self.assertEqual(detail_resp.status_code, 200)
            detail = detail_resp.json()
            if detail.get("fearless_locked"):
                found = detail
                break

        self.assertIsNotNone(found, "Expected at least one Game 3 preset with fearless_locked")
        self.assertEqual(len(found["fearless_locked"]), 20)
        own_picks = {
            found["blue"][f"pick{i}"] for i in range(1, 6)
        } | {
            found["red"][f"pick{i}"] for i in range(1, 6)
        }
        self.assertTrue(own_picks.isdisjoint(set(found["fearless_locked"])))

        g1_list = self.client.get("/api/v1/draft/presets?season=16&q=Game+1&limit=5")
        self.assertEqual(g1_list.status_code, 200)
        g1_id = g1_list.json()["presets"][0]["game_id"]
        g1_detail = self.client.get(f"/api/v1/draft/presets/{g1_id}").json()
        self.assertEqual(g1_detail["fearless_locked"], [])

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

    def test_invalid_patch_handling(self):
        resp_meta = self.client.get("/api/v1/meta?season=16&league=All+Major&patch=invalid")
        self.assertEqual(resp_meta.status_code, 200)

        resp_champ = self.client.get("/api/v1/meta/Ahri?season=16&league=All+Major&patch=invalid")
        self.assertEqual(resp_champ.status_code, 200)
        self.assertEqual(resp_champ.json()["kpi"]["total_games"], 0)

        resp_lb = self.client.get("/api/v1/leaderboard?season=16&patch=invalid")
        self.assertEqual(resp_lb.status_code, 200)
        data_lb = resp_lb.json()
        self.assertEqual(data_lb["total_count"], 0)
        self.assertEqual(len(data_lb["rows"]), 0)

    def test_unplayed_champion_detail_kpi_zeroes(self):
        # Find an unplayed champion in meta on LCK patch 16.05
        resp_meta = self.client.get("/api/v1/meta?season=16&league=LCK&patch=16.05")
        self.assertEqual(resp_meta.status_code, 200)
        data = resp_meta.json()
        unplayed_champ = None
        for col in data["roles"]:
            for c in col["champions"]:
                if c.get("games", 0) == 0:
                    unplayed_champ = c["champion"]
                    break
            if unplayed_champ:
                break

        self.assertIsNotNone(unplayed_champ, "Expected at least one unplayed champion on patch 16.05")
        resp_detail = self.client.get(f"/api/v1/meta/{unplayed_champ}?season=16&league=LCK&patch=16.05")
        self.assertEqual(resp_detail.status_code, 200)
        kpi = resp_detail.json()["kpi"]
        self.assertEqual(kpi["total_games"], 0)
        self.assertEqual(kpi["wins"], 0)
        self.assertEqual(kpi["losses"], 0)
        self.assertEqual(kpi["winrate"], 0.0)
        self.assertEqual(kpi["presence"], 0.0)

    def test_meta_champion_includes_synergies_and_patch_trend(self):
        resp = self.client.get("/api/v1/meta/Aatrox?season=16&league=All+Major&patch=All+Patches")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("top_synergies", data)
        self.assertIn("patch_trend", data)
        self.assertIsInstance(data["top_synergies"], list)
        self.assertIsInstance(data["patch_trend"], list)
        self.assertGreater(len(data["patch_trend"]), 0)

    def test_team_scouting_endpoints(self):
        list_resp = self.client.get("/api/v1/scout/teams/list?season=16&league=LCK")
        self.assertEqual(list_resp.status_code, 200)
        list_data = list_resp.json()
        self.assertEqual(list_data["season"], 16)
        self.assertEqual(list_data["league"], "LCK")
        self.assertGreater(len(list_data["teams"]), 0)

        team_name = list_data["teams"][0]
        detail_resp = self.client.get(f"/api/v1/scout/team/{team_name}?season=16&league=LCK")
        self.assertEqual(detail_resp.status_code, 200)
        team_data = detail_resp.json()
        self.assertEqual(team_data["team"], team_name)
        self.assertGreater(team_data["total_games"], 0)
        self.assertEqual(team_data["wins"] + team_data["losses"], team_data["total_games"])
        self.assertGreater(len(team_data["priority_picks"]), 0)
        self.assertGreater(len(team_data["bans_against_team"]), 0)
        self.assertGreater(len(team_data["players"]), 0)
        self.assertGreater(len(team_data["players"][0]["champion_pool"]), 0)

    def test_static_spa_serving(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/html", resp.headers.get("content-type", ""))
        self.assertIn("LoL Pro Intelligence", resp.text)


if __name__ == "__main__":
    unittest.main()
