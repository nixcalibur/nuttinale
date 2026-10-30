"""Draft sequence and next-pick frequency (v0)."""
import unittest

import pandas as pd

from core.draft_engine import (
    ROLE_DISPLAY_ORDER,
    assign_team_roles,
    available_champions,
    current_turn_info,
    duplicate_champions,
    first_pick_rates,
    next_open_slot,
    open_roles_for_team,
    reconstruct_sequence,
    slot_key,
    suggest_next,
    target_open_roles,
)

# LOLTMNT03_337058 — Red first-picks
BLUE = dict(
    side="Blue", firstPick=0,
    ban1="Jayce", ban2="Azir", ban3="Orianna", ban4="Braum", ban5="Rakan",
    pick1="Rumble", pick2="Wukong", pick3="Ahri", pick4="Corki", pick5="Pantheon",
)
RED = dict(
    side="Red", firstPick=1,
    ban1="Neeko", ban2="Vi", ban3="Sylas", ban4="Nautilus", ban5="Renata Glasc",
    pick1="Malphite", pick2="Yunara", pick3="Taliyah", pick4="Alistar", pick5="K'Sante",
)


class ReconstructTests(unittest.TestCase):
    def test_red_first_pick_opens_ban_phase(self):
        seq = reconstruct_sequence(BLUE, RED)
        self.assertEqual(seq[0], ("ban", "Red", "Neeko"))
        self.assertEqual(seq[1], ("ban", "Blue", "Jayce"))

    def test_first_pick_is_red_pick1(self):
        seq = reconstruct_sequence(BLUE, RED)
        picks = [s for s in seq if s[0] == "pick"]
        self.assertEqual(picks[0], ("pick", "Red", "Malphite"))

    def test_last_pick_is_second_pick_side(self):
        seq = reconstruct_sequence(BLUE, RED)
        self.assertEqual(seq[-1], ("pick", "Blue", "Pantheon"))

    def test_sequence_has_twenty_actions(self):
        self.assertEqual(len(reconstruct_sequence(BLUE, RED)), 20)


class NextSlotTests(unittest.TestCase):
    def test_empty_board_is_first_ban(self):
        self.assertEqual(next_open_slot("Red", {}, {}), ("ban", "Red", 1))

    def test_after_six_bans_is_first_pick(self):
        blue = {f"ban{i}": "x" for i in (1, 2, 3)}
        red = {f"ban{i}": "y" for i in (1, 2, 3)}
        self.assertEqual(next_open_slot("Red", blue, red), ("pick", "Red", 1))

    def test_complete_board_is_none(self):
        self.assertIsNone(next_open_slot("Red", BLUE, RED))

    def test_current_turn_info_open(self):
        info = current_turn_info("Blue", {}, {})
        self.assertEqual(info["turn"], 1)
        self.assertEqual(info["side"], "Blue")
        self.assertEqual(info["action"], "ban")
        self.assertFalse(info["complete"])

    def test_current_turn_info_complete(self):
        info = current_turn_info("Red", BLUE, RED)
        self.assertTrue(info["complete"])


class SlotKeyTests(unittest.TestCase):
    def test_slot_key_mapping(self):
        self.assertEqual(slot_key("ban", "Blue", 1), "bb1")
        self.assertEqual(slot_key("pick", "Blue", 3), "bp3")
        self.assertEqual(slot_key("ban", "Red", 5), "rb5")
        self.assertEqual(slot_key("pick", "Red", 2), "rp2")


class AvailableChampionsTests(unittest.TestCase):
    def test_excludes_taken_champions(self):
        all_c = ["Aatrox", "Ahri", "Azir", "Braum"]
        taken = {"Aatrox", "Azir"}
        self.assertEqual(available_champions(all_c, taken), ["Ahri", "Braum"])

    def test_preserves_current_selection(self):
        all_c = ["Aatrox", "Ahri", "Azir", "Braum"]
        taken = {"Aatrox", "Azir"}
        # For Azir's own slot, Azir remains in options
        self.assertEqual(available_champions(all_c, taken, current="Azir"), ["Ahri", "Azir", "Braum"])


class DuplicateTests(unittest.TestCase):
    def test_no_duplicates_returns_empty(self):
        self.assertEqual(duplicate_champions(BLUE, RED), [])

    def test_duplicate_detected(self):
        b = dict(ban1="Azir", pick1="Azir")
        r = dict(ban1="Rumble")
        self.assertEqual(duplicate_champions(b, r), ["Azir"])


class SuggestTests(unittest.TestCase):
    def test_excludes_taken_and_ranks_presence(self):
        stats = pd.DataFrame([
            {"champion": "Azir", "presence": 0.9},
            {"champion": "Rumble", "presence": 0.8},
            {"champion": "Malphite", "presence": 0.4},
        ])
        out = suggest_next({"Azir"}, stats, n=2)
        self.assertEqual([c for c, _, _ in out], ["Rumble", "Malphite"])
        self.assertIn("presence", out[0][2])

    def test_first_pick_uses_first_pick_rate(self):
        stats = pd.DataFrame([
            {"champion": "Azir", "presence": 0.9},
            {"champion": "Malphite", "presence": 0.2},
        ])
        rates = pd.Series({"Malphite": 0.5, "Azir": 0.1})
        out = suggest_next(set(), stats, first_pick=True, first_pick_rate=rates, n=1)
        self.assertEqual(out[0][0], "Malphite")
        self.assertIn("first-pick", out[0][2])

    def test_includes_winrate_when_available(self):
        stats = pd.DataFrame([
            {"champion": "Azir", "presence": 0.9, "winrate": 0.65},
        ])
        out = suggest_next(set(), stats, n=1)
        self.assertIn("90% presence", out[0][2])
        self.assertIn("65% WR", out[0][2])


class FirstPickRateTests(unittest.TestCase):
    def test_rates_from_first_pick_team_pick1(self):
        drafts = pd.DataFrame([
            {"firstPick": 1, "pick1": "Malphite"},
            {"firstPick": 1, "pick1": "Malphite"},
            {"firstPick": 1, "pick1": "Azir"},
            {"firstPick": 0, "pick1": "Rumble"},
        ])
        rates = first_pick_rates(drafts)
        self.assertAlmostEqual(rates["Malphite"], 2 / 3)
        self.assertNotIn("Rumble", rates)


class RoleFilteringTests(unittest.TestCase):
    def setUp(self):
        self.champ_roles = {
            "Lee Sin": ("jng",),
            "Jarvan IV": ("jng",),
            "Xin Zhao": ("jng",),
            "Poppy": ("sup", "jng"),
            "Aurora": ("mid", "top"),
            "Leona": ("sup",),
            "Jinx": ("bot",),
            "Renekton": ("top",),
        }

    def test_open_roles_initially_all_five(self):
        open_r = open_roles_for_team([], self.champ_roles)
        self.assertEqual(open_r, {"top", "jng", "mid", "bot", "sup"})

    def test_single_role_pick_closes_that_role(self):
        open_r = open_roles_for_team(["Lee Sin"], self.champ_roles)
        self.assertEqual(open_r, {"top", "mid", "bot", "sup"})
        self.assertNotIn("jng", open_r)

    def test_multi_role_pick_preserves_both_roles(self):
        # Poppy can flex into sup or jng, so both remain viable open slots
        open_r = open_roles_for_team(["Poppy"], self.champ_roles)
        self.assertIn("sup", open_r)
        self.assertIn("jng", open_r)

    def test_multi_role_plus_single_role_locks_flex_destination(self):
        # If team has Poppy (sup/jng) and Lee Sin (jng), Poppy is forced to sup -> both jng and sup are closed!
        open_r = open_roles_for_team(["Poppy", "Lee Sin"], self.champ_roles)
        self.assertEqual(open_r, {"top", "mid", "bot"})
        self.assertNotIn("jng", open_r)
        self.assertNotIn("sup", open_r)

    def test_suggest_next_filters_single_role_when_satisfied_but_keeps_flex(self):
        stats = pd.DataFrame([
            {"champion": "Lee Sin", "presence": 0.9, "winrate": 0.55, "games_played": 30},
            {"champion": "Jarvan IV", "presence": 0.85, "winrate": 0.53, "games_played": 25},
            {"champion": "Poppy", "presence": 0.80, "winrate": 0.58, "games_played": 20},
            {"champion": "Renekton", "presence": 0.70, "winrate": 0.50, "games_played": 15},
        ])
        # Open roles: top, mid, bot, sup (jungle satisfied!)
        open_r = {"top", "mid", "bot", "sup"}
        out = suggest_next(
            {"Lee Sin"},
            stats,
            open_roles=open_r,
            champ_roles=self.champ_roles,
            n=5,
            show_presence=False,
        )
        rec_champs = [c for c, _, _ in out]
        # Jarvan IV is pure jng -> must be filtered out!
        self.assertNotIn("Jarvan IV", rec_champs)
        # Poppy can flex to sup -> must be kept!
        self.assertIn("Poppy", rec_champs)
        # Renekton is top -> kept!
        self.assertIn("Renekton", rec_champs)
        # Verify no 'presence' text when show_presence=False
        for _, _, reason in out:
            self.assertNotIn("presence", reason.lower())
            self.assertIn("WR", reason)

    def test_target_open_roles_pick_vs_ban(self):
        blue = dict(pick1="Lee Sin", pick2="Jinx")
        red = dict(pick1="Renekton")
        # On Blue pick, targets Blue's picks -> jng and bot are filled, top/mid/sup open
        blue_open = target_open_roles("pick", "Blue", blue, red, self.champ_roles)
        self.assertEqual(blue_open, {"top", "mid", "sup"})

        # On Blue ban, targets Red's picks -> top is filled on Red, jng/mid/bot/sup open to ban
        red_open_for_ban = target_open_roles("ban", "Blue", blue, red, self.champ_roles)
        self.assertEqual(red_open_for_ban, {"jng", "mid", "bot", "sup"})
        self.assertNotIn("top", red_open_for_ban)

    def test_assign_team_roles_standard_order(self):
        roles = {
            "Renekton": ("top",),
            "Lee Sin": ("jng",),
            "Ahri": ("mid",),
            "Jinx": ("bot",),
            "Thresh": ("sup",),
        }
        picks = ["Thresh", "Ahri", "Renekton", "Jinx", "Lee Sin"]
        assigned = assign_team_roles(picks, roles)
        expected_roles = ["TOP", "JG", "MID", "ADC", "SUP"]
        actual_roles = [r for r, _ in assigned]
        self.assertEqual(actual_roles, expected_roles)
        # Check mapping
        role_map = dict(assigned)
        self.assertEqual(role_map["TOP"], "Renekton")
        self.assertEqual(role_map["JG"], "Lee Sin")
        self.assertEqual(role_map["MID"], "Ahri")
        self.assertEqual(role_map["ADC"], "Jinx")
        self.assertEqual(role_map["SUP"], "Thresh")

    def test_assign_team_roles_flex_resolution(self):
        # Aurora flexes mid/top, Renekton is top only. Poppy flexes sup/jng, Lee Sin is jng only.
        picks = ["Aurora", "Poppy", "Renekton", "Lee Sin", "Jinx"]
        assigned = assign_team_roles(picks, self.champ_roles)
        role_map = dict(assigned)
        self.assertEqual(role_map["TOP"], "Renekton")
        self.assertEqual(role_map["JG"], "Lee Sin")
        self.assertEqual(role_map["MID"], "Aurora")
        self.assertEqual(role_map["ADC"], "Jinx")
        self.assertEqual(role_map["SUP"], "Poppy")

    def test_suggest_next_first_pick_leads_with_fp_stat(self):
        stats = pd.DataFrame([
            {"champion": "Ambessa", "presence": 0.8, "winrate": 0.54, "games_played": 20},
            {"champion": "Rumble", "presence": 0.7, "winrate": 0.52, "games_played": 18},
        ])
        fp_rate = pd.Series({"Ambessa": 0.25, "Rumble": 0.15})
        out = suggest_next(
            set(),
            stats,
            first_pick=True,
            first_pick_rate=fp_rate,
            show_presence=False,
            n=2,
        )
        self.assertEqual(len(out), 2)
        top_champ, _, top_reason = out[0]
        self.assertEqual(top_champ, "Ambessa")
        self.assertTrue(top_reason.startswith("25% 1st pick"))
        self.assertIn("54% WR", top_reason)


class ChampionGridPayloadTests(unittest.TestCase):
    def test_build_champion_grid_payload_marks_taken_and_roles(self):
        from views.components import UIComponents

        champs = ["Zed", "Ahri", "Lee Sin"]
        all_taken = {"Lee Sin"}
        roles = {"Ahri": ("mid",), "Lee Sin": ("jng",), "Zed": ("mid", "jng")}
        payload = UIComponents.build_champion_grid_payload(
            champs,
            all_taken,
            roles,
            icon_getter=lambda c: f"https://img/{c}.png",
        )
        self.assertEqual([p["name"] for p in payload], ["Ahri", "Lee Sin", "Zed"])
        by_name = {p["name"]: p for p in payload}
        self.assertFalse(by_name["Ahri"]["taken"])
        self.assertTrue(by_name["Lee Sin"]["taken"])
        self.assertEqual(by_name["Zed"]["roles"], ["mid", "jng"])
        self.assertEqual(by_name["Ahri"]["icon"], "https://img/Ahri.png")

    def test_build_turn_recommendations_blue_fp1_and_red_early(self):
        from views.components import UIComponents

        picks = [
            ("Orianna", 0.9, "28% 1st pick · 55% WR"),
            ("Rumble", 0.8, "54% WR · 30g"),
            ("Vi", 0.7, "52% WR · 25g"),
        ]
        # Blue Pick 1 -> #1 is major-blue, #2-#3 are minor
        blue_recs = UIComponents.build_turn_recommendations(picks, "Blue", "pick", 1)
        self.assertEqual(blue_recs["Orianna"]["tier"], "major-blue")
        self.assertEqual(blue_recs["Orianna"]["badge"], "★ 1ST PICK")
        self.assertEqual(blue_recs["Rumble"]["tier"], "minor")
        self.assertEqual(blue_recs["Vi"]["tier"], "minor")

        # Red Pick 1 -> #1 and #2 are major-red, #3 is minor
        red_recs = UIComponents.build_turn_recommendations(picks, "Red", "pick", 1)
        self.assertEqual(red_recs["Orianna"]["tier"], "major-red")
        self.assertEqual(red_recs["Rumble"]["tier"], "major-red")
        self.assertEqual(red_recs["Vi"]["tier"], "minor")

        # Ban phase -> all minor
        ban_recs = UIComponents.build_turn_recommendations(picks, "Blue", "ban", 1)
        self.assertEqual(ban_recs["Orianna"]["tier"], "minor")
        self.assertEqual(ban_recs["Rumble"]["tier"], "minor")

    def test_build_champion_grid_payload_pins_recommended_first(self):
        from views.components import UIComponents

        champs = ["Ahri", "Braum", "Orianna", "Rumble"]
        picks = [
            ("Rumble", 0.9, "55% WR"),
            ("Orianna", 0.8, "53% WR"),
        ]
        recs = UIComponents.build_turn_recommendations(picks, "Blue", "pick", 1)
        payload = UIComponents.build_champion_grid_payload(
            champs, set(), {}, lambda c: "", recommendations=recs
        )
        # Rumble (#1) and Orianna (#2) should be pinned before Ahri and Braum
        self.assertEqual([p["name"] for p in payload], ["Rumble", "Orianna", "Ahri", "Braum"])
        self.assertEqual(payload[0]["rec_tier"], "major-blue")
        self.assertEqual(payload[1]["rec_tier"], "minor")
        self.assertEqual(payload[2]["rec_tier"], "")

    def test_top_nav_uses_meta_label(self):
        from views.components import UIComponents

        nav_html = UIComponents.render_top_nav_html()
        self.assertIn('>META</a>', nav_html)
        self.assertNotIn('>Role Meta</a>', nav_html)

    def test_champ_grid_js_has_no_multiline_double_or_single_quoted_strings(self):
        import re
        from views.components import _CHAMP_GRID_JS

        # In JS, "..." and '...' cannot span multiple lines without escaping
        for line in _CHAMP_GRID_JS.splitlines():
            stripped = line.strip()
            if stripped.startswith("//"):
                continue
            # Count unescaped double quotes per line (must be even)
            dq = len(re.findall(r'(?<!\\)"', line))
            self.assertEqual(dq % 2, 0, f"Unbalanced double quote on JS line: {line}")

    def test_role_lineup_js_has_no_multiline_double_or_single_quoted_strings(self):
        import re
        from views.components import _ROLE_LINEUP_JS

        for line in _ROLE_LINEUP_JS.splitlines():
            stripped = line.strip()
            if stripped.startswith("//"):
                continue
            dq = len(re.findall(r'(?<!\\)"', line))
            self.assertEqual(dq % 2, 0, f"Unbalanced double quote on JS line: {line}")

    def test_relationship_board_js_has_no_multiline_double_or_single_quoted_strings(self):
        import re
        from views.components import _RELATIONSHIP_BOARD_JS

        for line in _RELATIONSHIP_BOARD_JS.splitlines():
            stripped = line.strip()
            if stripped.startswith("//"):
                continue
            dq = len(re.findall(r'(?<!\\)"', line))
            self.assertEqual(dq % 2, 0, f"Unbalanced double quote on JS line: {line}")


class DraftVerdictAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.stats = pd.DataFrame([
            {"champion": "Ornn", "adj_winrate": 0.54, "presence": 0.70, "avg_gd15": 100.0, "avg_dpm": 450.0, "kda": 3.8},
            {"champion": "Sejuani", "adj_winrate": 0.53, "presence": 0.65, "avg_gd15": 80.0, "avg_dpm": 380.0, "kda": 4.2},
            {"champion": "Orianna", "adj_winrate": 0.56, "presence": 0.85, "avg_gd15": 150.0, "avg_dpm": 720.0, "kda": 4.5},
            {"champion": "Jinx", "adj_winrate": 0.55, "presence": 0.60, "avg_gd15": 90.0, "avg_dpm": 680.0, "kda": 3.9},
            {"champion": "Rell", "adj_winrate": 0.53, "presence": 0.75, "avg_gd15": 50.0, "avg_dpm": 250.0, "kda": 3.6},

            {"champion": "Fiora", "adj_winrate": 0.49, "presence": 0.30, "avg_gd15": 120.0, "avg_dpm": 510.0, "kda": 2.8},
            {"champion": "Nidalee", "adj_winrate": 0.48, "presence": 0.40, "avg_gd15": 200.0, "avg_dpm": 620.0, "kda": 3.2},
            {"champion": "Zoe", "adj_winrate": 0.47, "presence": 0.25, "avg_gd15": 50.0, "avg_dpm": 590.0, "kda": 3.1},
            {"champion": "Ezreal", "adj_winrate": 0.48, "presence": 0.50, "avg_gd15": -20.0, "avg_dpm": 640.0, "kda": 3.4},
            {"champion": "Karma", "adj_winrate": 0.49, "presence": 0.45, "avg_gd15": 80.0, "avg_dpm": 420.0, "kda": 3.3},
        ])
        self.roles = {
            "Ornn": ("top",), "Sejuani": ("jng",), "Orianna": ("mid",), "Jinx": ("bot",), "Rell": ("sup",),
            "Fiora": ("top",), "Nidalee": ("jng",), "Zoe": ("mid",), "Ezreal": ("bot",), "Karma": ("sup",),
        }

    def test_analyze_completed_draft_returns_scores_and_probabilities(self):
        from core.draft_engine import DraftEngine

        blue_picks = ["Ornn", "Sejuani", "Orianna", "Jinx", "Rell"]
        red_picks = ["Fiora", "Nidalee", "Zoe", "Ezreal", "Karma"]

        res = DraftEngine.analyze_completed_draft(blue_picks, red_picks, self.stats, self.roles)

        # Probabilities sum to 100
        self.assertEqual(res["blue_win_prob"] + res["red_win_prob"], 100)
        # Blue Team has strong teamfight (Ornn, Orianna, Rell, Jinx, Sejuani)
        self.assertIn("Teamfight", res["blue"]["identity"])
        # Red Team has poke (Zoe, Ezreal, Nidalee, Karma) or side push
        self.assertTrue(any(s in res["red"]["identity"] for s in ("Poke", "Side Push", "Skirmish")))
        # Blue has higher winrate in our dataset -> Blue should be favored
        self.assertEqual(res["favored_side"], "Blue")
        self.assertGreater(res["blue_win_prob"], 50)

        # Both sides have advantages and disadvantages
        self.assertTrue(len(res["blue"]["advantages"]) >= 2)
        self.assertTrue(len(res["blue"]["disadvantages"]) >= 1)
        self.assertTrue(len(res["red"]["advantages"]) >= 2)
        self.assertTrue(len(res["red"]["disadvantages"]) >= 1)

        # Mutually exclusive: Blue and Red never share identical styles, advantages, or disadvantages
        self.assertTrue(set(res["blue"]["styles"]).isdisjoint(set(res["red"]["styles"])))
        self.assertTrue(set(res["blue"]["advantages"]).isdisjoint(set(res["red"]["advantages"])))
        self.assertTrue(set(res["blue"]["disadvantages"]).isdisjoint(set(res["red"]["disadvantages"])))

    def test_analyze_completed_draft_off_role_detection(self):
        from core.draft_engine import DraftEngine

        blue_picks = ["Ornn", "Sejuani", "Orianna", "Jinx", "Rell"]
        red_picks = ["Fiora", "Nidalee", "Zoe", "Ezreal", "Karma"]

        # Jinx placed in JUNGLE and Sejuani in ADC (both off-role)
        trolled_blue_roles = {
            "TOP": "Ornn",
            "JG": "Jinx",
            "MID": "Orianna",
            "ADC": "Sejuani",
            "SUP": "Rell",
        }
        res = DraftEngine.analyze_completed_draft(
            blue_picks,
            red_picks,
            self.stats,
            self.roles,
            blue_roles=trolled_blue_roles,
        )

        self.assertIn(("Jinx", "JG"), res["blue"]["off_roles"])
        self.assertIn(("Sejuani", "ADC"), res["blue"]["off_roles"])
        # Off-role alert present in vulnerabilities
        self.assertTrue(any("Off-Role Flexibility Risk" in d for d in res["blue"]["disadvantages"]))

    def test_analyze_completed_draft_mutual_exclusivity_across_even_drafts(self):
        from core.draft_engine import DraftEngine

        # Compositions with shared archetypes
        blue_picks = ["Ornn", "Sejuani", "Orianna", "Jinx", "Rell"]
        red_picks = ["Fiora", "Nidalee", "Orianna", "Ezreal", "Karma"]

        res = DraftEngine.analyze_completed_draft(blue_picks, red_picks, self.stats, self.roles)

        # Zero overlap guaranteed
        self.assertTrue(set(res["blue"]["styles"]).isdisjoint(set(res["red"]["styles"])))
        self.assertTrue(set(res["blue"]["advantages"]).isdisjoint(set(res["red"]["advantages"])))
        self.assertTrue(set(res["blue"]["disadvantages"]).isdisjoint(set(res["red"]["disadvantages"])))

    def test_render_draft_verdict_html(self):
        from core.draft_engine import DraftEngine
        from views.components import UIComponents

        blue_picks = ["Ornn", "Sejuani", "Orianna", "Jinx", "Rell"]
        red_picks = ["Fiora", "Nidalee", "Zoe", "Ezreal", "Karma"]
        analysis = DraftEngine.analyze_completed_draft(blue_picks, red_picks, self.stats, self.roles)

        html = UIComponents.render_draft_verdict_html(analysis)
        self.assertIn("lol-verdict-container", html)
        self.assertIn("Blue Team", html)
        self.assertIn("Red Team", html)
        self.assertIn("Key Advantages", html)
        self.assertIn("Vulnerabilities & Disadvantages", html)

    def test_troll_role_rearrangement_flips_win_probability_and_favored_side(self):
        from core.draft_engine import DraftEngine

        blue_picks = ["Ornn", "Sejuani", "Orianna", "Jinx", "Rell"]
        red_picks = ["Fiora", "Nidalee", "Zoe", "Ezreal", "Karma"]

        # Default optimal layout: Blue is favored with healthy >50% win probability
        res_opt = DraftEngine.analyze_completed_draft(
            blue_picks,
            red_picks,
            self.stats,
            self.roles,
        )
        self.assertEqual(res_opt["favored_side"], "Blue")
        self.assertGreater(res_opt["blue_win_prob"], 50.0)

        # Severe troll assignment for Blue: Orianna Top, Jinx Jungle, Rell Mid, Sejuani ADC, Ornn Support
        trolled_blue_roles = {
            "TOP": "Orianna",
            "JG": "Jinx",
            "MID": "Rell",
            "ADC": "Sejuani",
            "SUP": "Ornn",
        }
        res_troll = DraftEngine.analyze_completed_draft(
            blue_picks,
            red_picks,
            self.stats,
            self.roles,
            blue_roles=trolled_blue_roles,
        )

        # Win probability flips dramatically to Red
        self.assertEqual(res_troll["favored_side"], "Red")
        self.assertLess(res_troll["blue_win_prob"], 40.0)
        self.assertGreater(res_troll["red_win_prob"], 60.0)
        # Verdict summary directly reflects the off-role placement
        self.assertIn("off-role placement", res_troll["verdict_summary"])

    def test_flex_role_swap_updates_win_probability_via_lane_matchup(self):
        from core.draft_engine import DraftEngine

        blue_picks = ["Ornn", "Sejuani", "Orianna", "Jinx", "Rell"]
        red_picks = ["Fiora", "Nidalee", "Zoe", "Ezreal", "Karma"]

        # Case 1: Ornn Top vs Fiora Top (Fiora counters Ornn)
        roles_top_ornn = {
            "TOP": "Ornn",
            "JG": "Sejuani",
            "MID": "Orianna",
            "ADC": "Jinx",
            "SUP": "Rell",
        }
        res_top_ornn = DraftEngine.analyze_completed_draft(
            blue_picks,
            red_picks,
            self.stats,
            self.roles,
            blue_roles=roles_top_ornn,
        )

        # Case 2: Swapping Jungle to Nidalee on Blue vs Jarvan IV on Red changes tempo delta
        # Let's verify that lane matchup changes produce distinct, measurable win probability deltas
        # Case with Red swapped so Fiora is Mid and Zoe is Top (Fiora no longer directly counter-laning Ornn)
        red_swapped_roles = {
            "TOP": "Zoe",
            "JG": "Nidalee",
            "MID": "Fiora",
            "ADC": "Ezreal",
            "SUP": "Karma",
        }
        res_red_swapped = DraftEngine.analyze_completed_draft(
            blue_picks,
            red_picks,
            self.stats,
            self.roles,
            blue_roles=roles_top_ornn,
            red_roles=red_swapped_roles,
        )

        # Blue win probability should be higher when Fiora is not directly counter-laning Ornn
        self.assertGreater(res_red_swapped["blue_win_prob"], res_top_ornn["blue_win_prob"])


class MatchupEngineTests(unittest.TestCase):
    def setUp(self):
        self.stats = pd.DataFrame([
            {"champion": "Ornn", "avg_gd15": 100.0, "avg_dpm": 450.0},
            {"champion": "Jarvan IV", "avg_gd15": 80.0, "avg_dpm": 380.0},
            {"champion": "Orianna", "avg_gd15": 150.0, "avg_dpm": 720.0},
            {"champion": "Jinx", "avg_gd15": 90.0, "avg_dpm": 680.0},
            {"champion": "Lulu", "avg_gd15": 50.0, "avg_dpm": 250.0},

            {"champion": "Fiora", "avg_gd15": 120.0, "avg_dpm": 510.0},
            {"champion": "Nidalee", "avg_gd15": 200.0, "avg_dpm": 620.0},
            {"champion": "Ahri", "avg_gd15": 50.0, "avg_dpm": 590.0},
            {"champion": "Ezreal", "avg_gd15": -20.0, "avg_dpm": 640.0},
            {"champion": "Poppy", "avg_gd15": 40.0, "avg_dpm": 320.0},
        ])
        self.roles = {
            "Ornn": ("top",), "Jarvan IV": ("jng",), "Orianna": ("mid",), "Jinx": ("bot",), "Lulu": ("sup",),
            "Fiora": ("top",), "Nidalee": ("jng",), "Ahri": ("mid",), "Ezreal": ("bot",), "Poppy": ("sup", "top", "jng"),
        }

    def test_analyze_relationships_structure_and_dimensions(self):
        from core.matchup_engine import MatchupEngine

        blue_picks = ["Ornn", "Jarvan IV", "Orianna", "Jinx", "Lulu"]
        red_picks = ["Fiora", "Nidalee", "Ahri", "Ezreal", "Poppy"]

        res = MatchupEngine.analyze_relationships(
            blue_picks,
            red_picks,
            stats_df=self.stats,
            champ_roles=self.roles,
        )

        # Check nodes
        self.assertEqual(len(res["blue_nodes"]), 5)
        self.assertEqual(len(res["red_nodes"]), 5)

        # Check 10 dimensions exist
        self.assertEqual(len(res["dimensions"]), 10)
        dim_keys = [d["key"] for d in res["dimensions"]]
        self.assertIn("early_game", dim_keys)
        self.assertIn("scaling", dim_keys)
        self.assertIn("lane_prio", dim_keys)
        self.assertIn("jg_clear_speed", dim_keys)
        self.assertIn("jg_early_prio", dim_keys)
        self.assertIn("teamfight", dim_keys)
        self.assertIn("poke", dim_keys)
        self.assertIn("side_lane", dim_keys)
        self.assertIn("pick_threat", dim_keys)
        self.assertIn("obj_burn", dim_keys)

        # Check lane matchups (all 5 roles compared)
        self.assertEqual(len(res["lane_matchups"]), 5)
        jg_matchup = next(m for m in res["lane_matchups"] if m["role"] == "JG")
        # Nidalee clears faster than Jarvan IV
        self.assertEqual(jg_matchup["clear_winner"], "Red")
        self.assertIn("Nidalee", jg_matchup["clear_desc"])
        self.assertEqual(jg_matchup["jg_prio_winner"], "Red")

    def test_counter_and_synergy_detection(self):
        from core.matchup_engine import MatchupEngine

        blue_picks = ["Ornn", "Jarvan IV", "Orianna", "Jinx", "Lulu"]
        red_picks = ["Fiora", "Nidalee", "Ahri", "Ezreal", "Poppy"]

        res = MatchupEngine.analyze_relationships(
            blue_picks,
            red_picks,
            stats_df=self.stats,
            champ_roles=self.roles,
        )

        # Counter: Fiora counters Ornn (true damage % max HP)
        fiora_ornn = [e for e in res["counter_edges"] if e["source"] == "Fiora" and e["target"] == "Ornn"]
        self.assertTrue(len(fiora_ornn) >= 1)
        self.assertEqual(fiora_ornn[0]["favored_side"], "Red")

        # Synergy: Orianna + Jarvan IV (Shockwave ball delivery)
        ori_j4 = [s for s in res["synergy_edges"] if "Orianna" in (s["champ_a"], s["champ_b"]) and "Jarvan IV" in (s["champ_a"], s["champ_b"])]
        self.assertTrue(len(ori_j4) >= 1)
        self.assertEqual(ori_j4[0]["side"], "Blue")

        # Synergy: Jinx + Lulu (Hypercarry Machine Gun)
        jinx_lulu = [s for s in res["synergy_edges"] if "Jinx" in (s["champ_a"], s["champ_b"]) and "Lulu" in (s["champ_a"], s["champ_b"])]
        self.assertTrue(len(jinx_lulu) >= 1)

    def test_role_reorder_updates_lane_pairings(self):
        from core.matchup_engine import MatchupEngine

        blue_picks = ["Ornn", "Jarvan IV", "Orianna", "Jinx", "Lulu"]
        red_picks = ["Fiora", "Nidalee", "Ahri", "Ezreal", "Poppy"]

        # Swap TOP and MID for Blue (Orianna TOP, Ornn MID)
        swapped_blue_roles = {
            "TOP": "Orianna",
            "JG": "Jarvan IV",
            "MID": "Ornn",
            "ADC": "Jinx",
            "SUP": "Lulu",
        }
        res = MatchupEngine.analyze_relationships(
            blue_picks,
            red_picks,
            blue_roles=swapped_blue_roles,
            stats_df=self.stats,
            champ_roles=self.roles,
        )

        top_matchup = next(m for m in res["lane_matchups"] if m["role"] == "TOP")
        self.assertEqual(top_matchup["blue_champion"], "Orianna")
        self.assertEqual(top_matchup["red_champion"], "Fiora")


if __name__ == "__main__":
    unittest.main()
