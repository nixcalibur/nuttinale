"""Usability gate: heuristic layer offline, Noul layer only refines passes."""
import unittest
from unittest.mock import patch

import pandas as pd

from ingestion.patch_notes import parse_changes
from core.usability import filter_usable, heuristic_usable, note_usable


class HeuristicTests(unittest.TestCase):
    def test_drops_headers_short_and_garbled(self):
        self.assertFalse(heuristic_usable("Stats"))
        self.assertFalse(heuristic_usable("Bug Fix:"))  # <=12 chars
        self.assertFalse(heuristic_usable("AP ratio reduced to from ."))

    def test_does_not_flag_lines_ending_in_to(self):
        # former regex false positive: "spreads to." is a complete line
        self.assertTrue(
            heuristic_usable("Bug Fix: Now correctly consumes Blight stacks on targets it spreads to.")
        )

    def test_spaced_empty_transitions_flagged_without_flagging_spreads_to(self):
        self.assertFalse(heuristic_usable("AP ratio reduced to ."))
        self.assertFalse(heuristic_usable("Base damage increased from ."))
        self.assertTrue(heuristic_usable("Cooldown reduced to .5 from 1."))
        self.assertTrue(
            heuristic_usable("Bug Fix: Now correctly consumes Blight stacks on targets it spreads to.")
        )

    def test_passes_complete_lines(self):
        self.assertTrue(heuristic_usable("Base armor increased to 26 from 22."))


class FilterUsableTests(unittest.TestCase):
    def test_no_api_key_falls_back_to_heuristic(self):
        with patch("core.usability.UsabilityGate._load_key", return_value=None):
            out = filter_usable(["Base armor increased to 26 from 22.", "Threaded Volley"])
        # heuristic keeps both (>12 chars, no garble); dropping "Threaded Volley"
        # is the Noul layer's job, so offline it must survive
        self.assertEqual(out, [True, True])

    def test_noul_refines_heuristic_passes(self):
        with patch("core.usability.UsabilityGate._load_key", return_value="k"), \
             patch("core.usability.UsabilityGate.judge_lines", return_value={
                 "Threaded Volley": 0.04,
                 "Base armor increased to 26 from 22.": 0.93,
             }):
            out = filter_usable(["Threaded Volley", "Base armor increased to 26 from 22."])
        self.assertEqual(out, [False, True])

    def test_noul_never_resurrects_heuristic_drops(self):
        with patch("core.usability.UsabilityGate._load_key", return_value="k"), \
             patch("core.usability.UsabilityGate.judge_lines", return_value={"Stats": 0.99}):
            self.assertFalse(filter_usable(["Stats"])[0])

    def test_api_error_falls_back(self):
        with patch("core.usability.UsabilityGate._load_key", return_value="k"), \
             patch("core.usability.UsabilityGate.judge_lines", side_effect=ConnectionError("down")):
            out = filter_usable(["Base armor increased to 26 from 22."])
        self.assertEqual(out, [True])

    def test_note_usable_single_line(self):
        with patch("core.usability.UsabilityGate._load_key", return_value=None):
            self.assertTrue(note_usable("Slow duration increased to 2.5 seconds from 1.5."))


class ParseChangesHeaderTests(unittest.TestCase):
    WIKITEXT = (
        "== Champions ==\n"
        ";{{ci|Illaoi}}\n"
        "*Stats\n"
        "*General\n"
        "*Tentacle damage increased to {{as|100}} from {{as|90}}.\n"
        "== Trivia ==\n"
        "Nothing here.\n"
    )

    def test_header_bullets_not_emitted(self):
        df = parse_changes(self.WIKITEXT)
        self.assertEqual(len(df), 1)
        self.assertEqual(df.iloc[0]["category"], "buff")
        self.assertIn("increased", df.iloc[0]["line_clean"])


if __name__ == "__main__":
    unittest.main()
