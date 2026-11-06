"""Tests for UIComponents rendering helpers, Meta role cards, and Scouting Console."""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent.parent
_ARCHIVE = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
if str(_ARCHIVE) not in sys.path:
    sys.path.insert(0, str(_ARCHIVE))

import unittest
import pandas as pd
from views.components import UIComponents
from views.tabs_view import AnalyticsTabsView
from data.repository import StatsRepository
from data.ddragon import DataDragonClient


class UIComponentsTests(unittest.TestCase):
    def test_render_meta_stat_pills_html(self):
        html = UIComponents.render_meta_stat_pills_html(0.725, 0.542)
        self.assertIn("72%", html)
        self.assertIn("54%", html)
        self.assertIn("meta-stat-pill presence", html)
        self.assertIn("meta-stat-pill winrate", html)
        self.assertIn('title="Presence: 72.5%"', html)
        self.assertIn('title="Winrate: 54.2%"', html)

    def test_render_kpi_strip_html(self):
        metrics = [
            ("Presence", "85%", "#7aa2f7"),
            ("Win Rate", "54.2%", "#10b981"),
            ("GD@15", "+240", "#10b981"),
            ("Avg DPM", "610", "#e2e8f0"),
            ("Games", "142", "#94a3b8"),
        ]
        html = UIComponents.render_kpi_strip_html(metrics)
        self.assertIn("scout-kpi-strip", html)
        self.assertIn("scout-kpi-card", html)
        self.assertIn("85%", html)
        self.assertIn("Presence", html)
        self.assertIn("+240", html)

    def test_render_ratings_bars_html(self):
        ratings = [
            ("laning", "Laning Prowess", 9),
            ("teamfight", "Teamfight Impact", 7),
            ("scaling", "Late-Game Scaling", 4),
        ]
        html = UIComponents.render_ratings_bars_html(ratings)
        self.assertIn("scout-meters-box", html)
        self.assertIn("scout-meter-row", html)
        self.assertIn("Laning Prowess", html)
        self.assertIn("9/10", html)
        self.assertIn("width: 90%", html)
        self.assertIn("width: 70%", html)
        self.assertIn("width: 40%", html)

    def test_brief_rank_icon_html_compact(self):
        html = UIComponents.brief_rank_icon_html(1, "https://example.com/icon.png", size=30)
        self.assertIn("brief-rank-group", html)
        self.assertIn('width="30" height="30"', html)
        self.assertIn("1", html)

        html_default = UIComponents.brief_rank_icon_html(1, "https://example.com/icon.png")
        self.assertIn('width="46" height="46"', html_default)

    def test_tabs_view_card_helpers(self):
        repo = StatsRepository()
        ddragon = DataDragonClient()
        view = AnalyticsTabsView(repo, ddragon, {})

        c_html = view._render_counter_card_html("Gwen", "top", 0.667, 123.5, 18)
        self.assertIn("Gwen", c_html)
        self.assertIn("67% Win", c_html)
        self.assertIn("+124 GD15", c_html)
        self.assertIn("18 games", c_html)

        s_html = view._render_synergy_card_html("Ivern", 0.619, 0.119, 21)
        self.assertIn("Ivern", s_html)
        self.assertIn("62% WR", s_html)
        self.assertIn("+11.9% Lift", s_html)
        self.assertIn("21 games together", s_html)

    def test_meta_view_button_and_dropdown_interactions(self):
        from streamlit.testing.v1 import AppTest
        code = """
import streamlit as st
from data.repository import StatsRepository
from data.ddragon import DataDragonClient
from views.meta_view import RoleMetaView

repo = StatsRepository()
ddragon = DataDragonClient()
view = RoleMetaView(repo, ddragon)
df = repo.load_pro_stats()
view.render(df)
"""
        at = AppTest.from_string(code)
        at.run(timeout=30)
        self.assertFalse(at.exception, f"App load failed: {at.exception}")

        # Find meta role champion buttons
        meta_btns = [b for b in at.button if b.key and b.key.startswith("meta_btn_")]
        self.assertGreater(len(meta_btns), 0, "Role meta buttons should be present")

        # Click first champion button
        first_champ_name = meta_btns[0].label
        meta_btns[0].click().run(timeout=30)
        self.assertFalse(at.exception, f"Exception after clicking meta button: {at.exception}")
        self.assertEqual(at.session_state.meta_why_champ, first_champ_name)
        self.assertEqual(at.selectbox(key="meta_inspect_champ_dropdown").value, first_champ_name)

        # Click close button
        close_btn = at.button(key="close_meta_why_champ")
        self.assertIsNotNone(close_btn)
        close_btn.click().run(timeout=30)
        self.assertFalse(at.exception, f"Exception after clicking close button: {at.exception}")
        self.assertIsNone(at.session_state.meta_why_champ)
        self.assertEqual(at.selectbox(key="meta_inspect_champ_dropdown").value, "— Search / Inspect —")

        # Select a champion from the inspect dropdown
        at.selectbox(key="meta_inspect_champ_dropdown").select("Aatrox").run(timeout=30)
        self.assertFalse(at.exception, f"Exception after selecting from dropdown: {at.exception}")
        self.assertEqual(at.session_state.meta_why_champ, "Aatrox")

    def test_meta_view_season_selection(self):
        from streamlit.testing.v1 import AppTest
        code = """
import streamlit as st
from data.repository import StatsRepository
from data.ddragon import DataDragonClient
from views.meta_view import RoleMetaView

repo = StatsRepository()
ddragon = DataDragonClient()
view = RoleMetaView(repo, ddragon)
df = repo.load_pro_stats()
view.render(df)
"""
        at = AppTest.from_string(code)
        at.run(timeout=30)
        self.assertFalse(at.exception, f"App load failed: {at.exception}")

        # Check season selectbox exists
        s_box = at.selectbox(key="meta_season")
        self.assertIsNotNone(s_box)
        self.assertIn("Season 16 (2026)", s_box.options)
        self.assertIn("Season 15 (2025)", s_box.options)

        # Verify initial Season 16 patches include formerly skipped patches
        p_box_s16 = at.selectbox(key="meta_patch")
        self.assertIn("All Patches", p_box_s16.options)
        for expected_p in ["16.05", "16.12", "16.13", "16.18", "16.19", "16.20"]:
            self.assertIn(expected_p, p_box_s16.options, f"Patch {expected_p} should be present in Season 16 patch selector")

        # Switch to Season 15
        s_box.select("Season 15 (2025)").run(timeout=30)
        self.assertFalse(at.exception, f"Season switch failed: {at.exception}")
        self.assertEqual(at.session_state.meta_season, "Season 15 (2025)")

        # Verify patch selectbox contains Season 15 patches (including 15.01) and All Patches
        p_box = at.selectbox(key="meta_patch")
        self.assertIn("All Patches", p_box.options)
        self.assertIn("15.01", p_box.options)
        self.assertTrue(any(p.startswith("15.") for p in p_box.options if p != "All Patches"))

        # Select "All Patches"
        p_box.select("All Patches").run(timeout=30)
        self.assertFalse(at.exception, f"All Patches selection failed: {at.exception}")

    def test_tabs_view_season_selection(self):
        from streamlit.testing.v1 import AppTest
        code = """
import streamlit as st
from data.repository import StatsRepository
from data.ddragon import DataDragonClient
from views.tabs_view import AnalyticsTabsView

repo = StatsRepository()
ddragon = DataDragonClient()
view = AnalyticsTabsView(repo, ddragon, {})
df = repo.load_pro_stats()
view.render(df)
"""
        at = AppTest.from_string(code)
        at.run(timeout=30)
        self.assertFalse(at.exception, f"App load failed: {at.exception}")

        # Tab 1: Scout season select
        scout_s = at.selectbox(key="scout_season_select")
        self.assertIsNotNone(scout_s)
        self.assertIn("Season 16 (2026)", scout_s.options)
        self.assertIn("Season 15 (2025)", scout_s.options)
        self.assertIn("All Seasons", scout_s.options)

        # Switch season in Tab 1
        scout_s.select("Season 15 (2025)").run(timeout=30)
        self.assertFalse(at.exception, f"Scout season switch failed: {at.exception}")
        self.assertEqual(at.session_state.scout_season_select, "Season 15 (2025)")

    def test_render_footer_html(self):
        html = UIComponents.render_footer_html()
        self.assertIn("app-footer", html)
        self.assertIn("LoL Pro", html)
        self.assertIn("Intelligence", html)
        self.assertIn("Oracle's Elixir", html)
        self.assertIn("Seasons 15–16", html)


class ChampionGridPayloadTests(unittest.TestCase):
    def test_build_champion_grid_payload_marks_taken_and_roles(self):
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
        champs = ["Ahri", "Braum", "Orianna", "Rumble"]
        picks = [
            ("Rumble", 0.9, "55% WR"),
            ("Orianna", 0.8, "53% WR"),
        ]
        recs = UIComponents.build_turn_recommendations(picks, "Blue", "pick", 1)
        payload = UIComponents.build_champion_grid_payload(
            champs, set(), {}, lambda c: "", recommendations=recs
        )
        self.assertEqual([p["name"] for p in payload], ["Rumble", "Orianna", "Ahri", "Braum"])
        self.assertEqual(payload[0]["rec_tier"], "major-blue")
        self.assertEqual(payload[1]["rec_tier"], "minor")
        self.assertEqual(payload[2]["rec_tier"], "")

    def test_top_nav_uses_meta_label(self):
        nav_html = UIComponents.render_top_nav_html()
        self.assertIn('>META</a>', nav_html)
        self.assertNotIn('>Role Meta</a>', nav_html)

    def test_champ_grid_js_has_no_multiline_double_or_single_quoted_strings(self):
        import re
        from views.components import _CHAMP_GRID_JS

        for line in _CHAMP_GRID_JS.splitlines():
            stripped = line.strip()
            if stripped.startswith("//"):
                continue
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

    def test_render_draft_verdict_html(self):
        from core.draft_engine import DraftEngine

        stats = pd.DataFrame([
            {"champion": "Ornn", "adj_winrate": 0.54, "presence": 0.70, "avg_gd15": 100.0, "avg_dpm": 450.0, "kda": 3.8},
            {"champion": "Sejuani", "adj_winrate": 0.53, "presence": 0.65, "avg_gd15": 80.0, "avg_dpm": 380.0, "kda": 4.2},
            {"champion": "Orianna", "adj_winrate": 0.56, "presence": 0.85, "avg_gd15": 150.0, "avg_dpm": 720.0, "kda": 4.5},
            {"champion": "Jinx", "adj_winrate": 0.55, "presence": 0.60, "avg_gd15": 90.0, "avg_dpm": 680.0, "kda": 3.9},
            {"champion": "Rell", "adj_winrate": 0.53, "presence": 0.75, "avg_gd15": 50.0, "avg_dpm": 250.0, "kda": 3.6},
        ])
        roles = {
            "Ornn": ("top",), "Sejuani": ("jng",), "Orianna": ("mid",), "Jinx": ("adc",), "Rell": ("sup",),
            "Fiora": ("top",), "Nidalee": ("jng",), "Zoe": ("mid",), "Ezreal": ("adc",), "Karma": ("sup",),
        }
        blue_picks = ["Ornn", "Sejuani", "Orianna", "Jinx", "Rell"]
        red_picks = ["Fiora", "Nidalee", "Zoe", "Ezreal", "Karma"]
        analysis = DraftEngine.analyze_completed_draft(blue_picks, red_picks, stats, roles)

        html = UIComponents.render_draft_verdict_html(analysis)
        self.assertIn("lol-verdict-container", html)
        self.assertIn("Blue Team", html)
        self.assertIn("Red Team", html)
        self.assertIn("Key Advantages", html)
        self.assertIn("Vulnerabilities & Disadvantages", html)


if __name__ == "__main__":
    unittest.main()
