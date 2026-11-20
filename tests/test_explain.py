"""Priority explain bullets must cite numbers from stats/drafts."""
import unittest

import pandas as pd

from core.explainer import (
    ChampionExplainer,
    draft_recommendation_reasons,
    explain_priority,
    select_patch_notes,
)


class ExplainPriorityTests(unittest.TestCase):
    def test_presence_bullet_when_high(self):
        stats = pd.DataFrame([
            {
                "champion": "Cassiopeia",
                "patch": "16.16",
                "league": "LCK",
                "games_played": 10,
                "wins": 5,
                "bans": 20,
                "total_games": 40,
                "presence": 0.85,
                "pick_rate": 0.25,
                "ban_rate": 0.60,
                "winrate": 0.50,
            }
        ])
        drafts = pd.DataFrame(columns=[
            "gameid", "league", "patch", "side", "teamname", "firstPick",
            "ban1", "ban2", "ban3", "ban4", "ban5",
            "pick1", "pick2", "pick3", "pick4", "pick5", "result",
        ])
        changes = pd.DataFrame(columns=["patch", "champion", "category", "detail"])

        bullets = explain_priority("Cassiopeia", "16.16", "LCK", stats, drafts, changes)

        self.assertTrue(any("85%" in b and "presence" in b.lower() for b in bullets))

    def test_patch_note_bullet_when_buff(self):
        stats = pd.DataFrame([{
            "champion": "Cassiopeia", "patch": "16.16", "league": "LCK",
            "presence": 0.85, "pick_rate": 0.25, "ban_rate": 0.60, "winrate": 0.5,
        }])
        drafts = pd.DataFrame()
        changes = pd.DataFrame([{
            "patch": "16.16",
            "champion": "Cassiopeia",
            "category": "buff",
            "detail": "Base magic resistance increased to 33 from 30.",
        }, {
            "patch": "16.16",
            "champion": "Cassiopeia",
            "category": "change",
            "detail": "Stats",  # header noise — skip
        }])
        bullets = explain_priority("Cassiopeia", "16.16", "LCK", stats, drafts, changes)
        self.assertTrue(
            any("buff" in b.lower() and "magic resistance" in b.lower() for b in bullets),
            bullets,
        )
        self.assertFalse(any(b.strip().endswith("Stats") for b in bullets))

    def test_first_pick_bullet_when_share_high(self):
        stats = pd.DataFrame([{
            "champion": "Malphite", "patch": "16.16", "league": "LCK",
            "presence": 0.5, "pick_rate": 0.2, "ban_rate": 0.3, "winrate": 0.5,
        }])
        # 2 of 3 first picks are Malphite (~67% >= 5%)
        drafts = pd.DataFrame([
            {"patch": "16.16", "league": "LCK", "firstPick": 1, "pick1": "Malphite"},
            {"patch": "16.16", "league": "LCK", "firstPick": 1, "pick1": "Malphite"},
            {"patch": "16.16", "league": "LCK", "firstPick": 1, "pick1": "Azir"},
            {"patch": "16.16", "league": "LCK", "firstPick": 0, "pick1": "Rumble"},
        ])
        bullets = explain_priority("Malphite", "16.16", "LCK", stats, drafts, pd.DataFrame())
        self.assertTrue(any("first-pick" in b.lower() and "%" in b for b in bullets), bullets)

    def test_first_pick_omitted_below_threshold(self):
        stats = pd.DataFrame([{
            "champion": "Azir", "patch": "16.16", "league": "LCK",
            "presence": 0.5, "pick_rate": 0.2, "ban_rate": 0.3, "winrate": 0.5,
        }])
        # Azir is 1 of 25 first picks = 4% < 5%
        rows = [{"patch": "16.16", "league": "LCK", "firstPick": 1, "pick1": "Malphite"}] * 24
        rows.append({"patch": "16.16", "league": "LCK", "firstPick": 1, "pick1": "Azir"})
        drafts = pd.DataFrame(rows)
        bullets = explain_priority("Azir", "16.16", "LCK", stats, drafts, pd.DataFrame())
        self.assertFalse(any("first-pick" in b.lower() for b in bullets), bullets)

    def test_presence_delta_vs_previous_patch(self):
        stats = pd.DataFrame([
            {
                "champion": "Cassiopeia", "patch": "16.15", "league": "LCK",
                "presence": 0.40, "pick_rate": 0.2, "ban_rate": 0.2, "winrate": 0.5,
            },
            {
                "champion": "Cassiopeia", "patch": "16.16", "league": "LCK",
                "presence": 0.55, "pick_rate": 0.25, "ban_rate": 0.3, "winrate": 0.5,
            },
        ])
        bullets = explain_priority(
            "Cassiopeia", "16.16", "LCK", stats, pd.DataFrame(), pd.DataFrame()
        )
        self.assertTrue(
            any("15" in b and ("pp" in b.lower() or "presence" in b.lower()) and "16.15" in b for b in bullets),
            bullets,
        )

    def test_unknown_champ_returns_empty(self):
        stats = pd.DataFrame(columns=[
            "champion", "patch", "league", "presence", "pick_rate", "ban_rate", "winrate",
        ])
        drafts = pd.DataFrame()
        changes = pd.DataFrame()
        self.assertEqual(
            explain_priority("Nope", "16.16", None, stats, drafts, changes),
            [],
        )

    def test_latest_notes_on_or_before_selected_patch(self):
        # Viewing 15.18; champ last touched on 15.12 — still show those notes.
        stats = pd.DataFrame([{
            "champion": "Azir", "patch": "15.18", "league": "LCK",
            "presence": 0.5, "pick_rate": 0.2, "ban_rate": 0.3, "winrate": 0.5,
        }])
        changes = pd.DataFrame([
            {
                "patch": "15.10", "champion": "Azir", "category": "nerf",
                "detail": "Soldier attack damage reduced to 50 from 60.",
            },
            {
                "patch": "15.12", "champion": "Azir", "category": "buff",
                "detail": "Base armor increased to 26 from 22.",
            },
            {
                "patch": "15.20", "champion": "Azir", "category": "buff",
                "detail": "Future patch must not appear yet.",
            },
        ])
        bullets = explain_priority("Azir", "15.18", "LCK", stats, pd.DataFrame(), changes)
        self.assertTrue(
            any("buff" in b.lower() and "15.12" in b and "armor" in b.lower() for b in bullets),
            bullets,
        )
        self.assertFalse(any("15.20" in b or "Future" in b for b in bullets), bullets)
        self.assertFalse(any("15.10" in b for b in bullets), bullets)

    def test_skips_garbled_patch_notes(self):
        stats = pd.DataFrame([{
            "champion": "Azir", "patch": "15.18", "league": "LCK",
            "presence": 0.5, "pick_rate": 0.2, "ban_rate": 0.3, "winrate": 0.5,
        }])
        changes = pd.DataFrame([
            {
                "patch": "15.18", "champion": "Azir", "category": "nerf",
                "detail": "AP ratio reduced to from .",
            },
            {
                "patch": "15.18", "champion": "Azir", "category": "nerf",
                "detail": "Attack speed growth reduced to 5% from 5.5%.",
            },
        ])
        bullets = explain_priority("Azir", "15.18", "LCK", stats, pd.DataFrame(), changes)
        self.assertTrue(any("attack speed" in b.lower() for b in bullets), bullets)
        self.assertFalse(any("to from" in b.lower() for b in bullets), bullets)

    def test_dedupes_identical_note_details(self):
        stats = pd.DataFrame([{
            "champion": "Jayce", "patch": "15.23", "league": "LCK",
            "presence": 0.9, "pick_rate": 0.2, "ban_rate": 0.7, "winrate": 0.5,
        }])
        detail = "New Effect: Now deals 50 bonus physical damage to monsters."
        changes = pd.DataFrame([
            {"patch": "15.23", "champion": "Jayce", "category": "buff", "detail": detail},
            {"patch": "15.23", "champion": "Jayce", "category": "buff", "detail": detail},
        ])
        bullets = explain_priority("Jayce", "15.23", "LCK", stats, pd.DataFrame(), changes)
        note_bullets = [b for b in bullets if "buff" in b.lower() and "monsters" in b.lower()]
        self.assertEqual(len(note_bullets), 1, bullets)

    def test_multi_league_weighted_presence(self):
        # LCK: 10 games played, 10 bans, 20 total -> 100% presence
        # LPL: 10 games played, 10 bans, 80 total -> 25% presence
        # Combined weighted: (20 + 20) / 100 = 40% presence (unweighted mean would be 62.5%)
        stats = pd.DataFrame([
            {
                "champion": "Azir", "patch": "16.16", "league": "LCK",
                "games_played": 10, "wins": 6, "bans": 10, "total_games": 20,
                "presence": 1.0, "pick_rate": 0.5, "ban_rate": 0.5, "winrate": 0.6,
            },
            {
                "champion": "Azir", "patch": "16.16", "league": "LPL",
                "games_played": 10, "wins": 4, "bans": 10, "total_games": 80,
                "presence": 0.25, "pick_rate": 0.125, "ban_rate": 0.125, "winrate": 0.4,
            },
        ])
        bullets = explain_priority("Azir", "16.16", None, stats, pd.DataFrame(), pd.DataFrame())
        self.assertTrue(any("40% presence" in b for b in bullets), bullets)
        self.assertFalse(any("62%" in b or "63%" in b for b in bullets), bullets)


class DraftRecommendationReasonsTests(unittest.TestCase):
    def test_reasons_contain_no_presence_text(self):
        stats = pd.DataFrame([{
            "champion": "Aurora", "patch": "15.18", "league": "LCK",
            "presence": 0.85, "pick_rate": 0.45, "ban_rate": 0.40,
            "winrate": 0.58, "games_played": 30, "avg_gd15": 320.0, "avg_dpm": 680.0, "kda": 4.2,
        }])
        champ_roles = {"Aurora": ("mid", "top")}
        reasons = draft_recommendation_reasons(
            "Aurora", "15.18", "LCK", stats, None, None, champ_roles=champ_roles
        )
        self.assertTrue(len(reasons) > 0)
        for r in reasons:
            self.assertNotIn("presence", r.lower())
        self.assertTrue(any("Flex threat" in r for r in reasons))

    def test_lane_bully_and_patch_note_signals(self):
        stats = pd.DataFrame([{
            "champion": "Renekton", "patch": "15.18", "league": "LCK",
            "presence": 0.70, "pick_rate": 0.40, "ban_rate": 0.30,
            "winrate": 0.54, "games_played": 25, "avg_gd15": 350.0, "avg_dpm": 500.0, "kda": 3.1,
        }])
        changes = pd.DataFrame([{
            "patch": "15.18", "champion": "Renekton", "category": "buff",
            "detail": "Q base damage increased to 70 from 60.",
        }])
        champ_roles = {"Renekton": ("top",)}
        reasons = draft_recommendation_reasons(
            "Renekton", "15.18", "LCK", stats, None, changes, champ_roles=champ_roles
        )
        self.assertTrue(any("Lane bully" in r for r in reasons))
        self.assertTrue(any("Buff on 15.18" in r for r in reasons))


class SelectPatchNotesTests(unittest.TestCase):
    def test_unsorted_frame_early_patch_and_garbled_duplicate_yields_later_clean_only(self):
        # Unsorted frame: first rows are an early patch and a garbled duplicate
        changes = pd.DataFrame([
            {
                "patch": "15.10",
                "champion": "Aatrox",
                "category": "buff",
                "detail": "Base health increased to 650 from 600.",
            },
            {
                "patch": "15.18",
                "champion": "Aatrox",
                "category": "buff",
                "detail": "AP ratio reduced to .",  # garbled spaced empty form
            },
            {
                "patch": "15.18",
                "champion": "Aatrox",
                "category": "buff",
                "detail": "Q damage increased to 50 from 40.",  # clean later line
            },
            {
                "patch": "15.18",
                "champion": "Aatrox",
                "category": "buff",
                "detail": "Q damage increased to 50 from 40.",  # duplicate of clean line
            },
            {
                "patch": "15.18",
                "champion": "Aatrox",
                "category": "change",
                "detail": "Stats",  # header noise
            },
            {
                "patch": "15.20",
                "champion": "Aatrox",
                "category": "buff",
                "detail": "W damage increased to 100 from 80.",  # future patch when querying 15.18
            },
        ])

        # Querying for patch 15.18:
        # - 15.20 is dropped (future relative to 15.18)
        # - 15.10 is not selected (15.18 is the latest on or before 15.18)
        # - "AP ratio reduced to ." is dropped by heuristic
        # - "Stats" is dropped by heuristic
        # - duplicate is deduplicated
        notes = select_patch_notes("Aatrox", "15.18", changes, limit=4)
        self.assertEqual(len(notes), 1)
        self.assertEqual(notes[0]["patch"], "15.18")
        self.assertEqual(notes[0]["category"], "buff")
        self.assertEqual(notes[0]["detail"], "Q damage increased to 50 from 40.")

        # Also verify explain_priority bullets use only the clean line
        stats = pd.DataFrame([{
            "champion": "Aatrox", "patch": "15.18", "league": "LCK",
            "presence": 0.8, "pick_rate": 0.4, "ban_rate": 0.4, "winrate": 0.5,
        }])
        bullets = explain_priority("Aatrox", "15.18", "LCK", stats, None, changes)
        note_bullets = [b for b in bullets if "Q damage" in b or "increased to" in b]
        self.assertEqual(len(note_bullets), 1)
        self.assertIn("Buff on 15.18: Q damage increased to 50 from 40.", note_bullets[0])
        self.assertFalse(any("15.10" in b for b in bullets))
        self.assertFalse(any("AP ratio" in b for b in bullets))


if __name__ == "__main__":
    unittest.main()
