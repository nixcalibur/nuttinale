"""Priority explain bullets must cite numbers from stats/drafts."""
import unittest

import pandas as pd

from explanation import explain_priority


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


if __name__ == "__main__":
    unittest.main()