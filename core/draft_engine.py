"""Draft sequence logic, role satisfaction matching, and next-action recommendations."""
import itertools
from dataclasses import dataclass
import pandas as pd

ALL_ROLES = ("top", "jng", "mid", "bot", "sup")

ROLE_DISPLAY_ORDER = (
    ("top", "TOP"),
    ("jng", "JG"),
    ("mid", "MID"),
    ("bot", "ADC"),
    ("sup", "SUP"),
)

# Tactical style tags & scores (1-3) for common pro champions
# Axes: teamfight (5v5), skirmish (2v2/3v3), poke (long-range/siege), side_push (1-3-1/split), pick (catch one-by-one), frontline
TACTICAL_PROFILES: dict[str, dict[str, int]] = {
    # Top
    "Aatrox": {"teamfight": 3, "skirmish": 3, "poke": 0, "side_push": 2, "pick": 1, "frontline": 2},
    "Ambessa": {"teamfight": 2, "skirmish": 3, "poke": 0, "side_push": 3, "pick": 2, "frontline": 1},
    "Camille": {"teamfight": 2, "skirmish": 3, "poke": 0, "side_push": 3, "pick": 3, "frontline": 1},
    "Fiora": {"teamfight": 1, "skirmish": 3, "poke": 0, "side_push": 3, "pick": 1, "frontline": 1},
    "Gnar": {"teamfight": 3, "skirmish": 2, "poke": 1, "side_push": 2, "pick": 2, "frontline": 2},
    "Gwen": {"teamfight": 3, "skirmish": 3, "poke": 0, "side_push": 3, "pick": 1, "frontline": 1},
    "Jax": {"teamfight": 2, "skirmish": 3, "poke": 0, "side_push": 3, "pick": 2, "frontline": 2},
    "Jayce": {"teamfight": 2, "skirmish": 2, "poke": 3, "side_push": 2, "pick": 1, "frontline": 0},
    "Kennen": {"teamfight": 3, "skirmish": 2, "poke": 1, "side_push": 2, "pick": 2, "frontline": 0},
    "K'Sante": {"teamfight": 3, "skirmish": 3, "poke": 0, "side_push": 2, "pick": 2, "frontline": 3},
    "Ornn": {"teamfight": 3, "skirmish": 1, "poke": 1, "side_push": 1, "pick": 2, "frontline": 3},
    "Renekton": {"teamfight": 2, "skirmish": 3, "poke": 0, "side_push": 2, "pick": 2, "frontline": 2},
    "Rumble": {"teamfight": 3, "skirmish": 3, "poke": 1, "side_push": 1, "pick": 1, "frontline": 1},
    "Sion": {"teamfight": 3, "skirmish": 1, "poke": 0, "side_push": 2, "pick": 1, "frontline": 3},
    "Twisted Fate": {"teamfight": 1, "skirmish": 2, "poke": 2, "side_push": 3, "pick": 3, "frontline": 0},

    # Jungle
    "Elise": {"teamfight": 1, "skirmish": 3, "poke": 0, "side_push": 0, "pick": 3, "frontline": 0},
    "Jarvan IV": {"teamfight": 3, "skirmish": 2, "poke": 0, "side_push": 0, "pick": 2, "frontline": 2},
    "Lee Sin": {"teamfight": 2, "skirmish": 3, "poke": 0, "side_push": 1, "pick": 3, "frontline": 1},
    "Maokai": {"teamfight": 3, "skirmish": 2, "poke": 1, "side_push": 0, "pick": 2, "frontline": 3},
    "Nidalee": {"teamfight": 1, "skirmish": 3, "poke": 3, "side_push": 1, "pick": 2, "frontline": 0},
    "Nocturne": {"teamfight": 2, "skirmish": 3, "poke": 0, "side_push": 2, "pick": 3, "frontline": 1},
    "Poppy": {"teamfight": 2, "skirmish": 2, "poke": 0, "side_push": 1, "pick": 2, "frontline": 3},
    "Sejuani": {"teamfight": 3, "skirmish": 2, "poke": 0, "side_push": 0, "pick": 2, "frontline": 3},
    "Skarner": {"teamfight": 3, "skirmish": 2, "poke": 0, "side_push": 0, "pick": 3, "frontline": 3},
    "Viego": {"teamfight": 3, "skirmish": 3, "poke": 0, "side_push": 1, "pick": 2, "frontline": 1},
    "Vi": {"teamfight": 2, "skirmish": 3, "poke": 0, "side_push": 0, "pick": 3, "frontline": 2},
    "Wukong": {"teamfight": 3, "skirmish": 3, "poke": 0, "side_push": 1, "pick": 2, "frontline": 2},
    "Xin Zhao": {"teamfight": 2, "skirmish": 3, "poke": 0, "side_push": 1, "pick": 2, "frontline": 2},

    # Mid
    "Ahri": {"teamfight": 2, "skirmish": 3, "poke": 1, "side_push": 2, "pick": 3, "frontline": 0},
    "Akali": {"teamfight": 2, "skirmish": 3, "poke": 0, "side_push": 2, "pick": 3, "frontline": 0},
    "Aurora": {"teamfight": 3, "skirmish": 2, "poke": 1, "side_push": 2, "pick": 2, "frontline": 0},
    "Azir": {"teamfight": 3, "skirmish": 2, "poke": 2, "side_push": 2, "pick": 2, "frontline": 0},
    "Corki": {"teamfight": 2, "skirmish": 2, "poke": 3, "side_push": 2, "pick": 1, "frontline": 0},
    "Hwei": {"teamfight": 3, "skirmish": 2, "poke": 3, "side_push": 1, "pick": 2, "frontline": 0},
    "LeBlanc": {"teamfight": 1, "skirmish": 3, "poke": 1, "side_push": 2, "pick": 3, "frontline": 0},
    "Orianna": {"teamfight": 3, "skirmish": 2, "poke": 2, "side_push": 1, "pick": 2, "frontline": 0},
    "Sylas": {"teamfight": 3, "skirmish": 3, "poke": 0, "side_push": 2, "pick": 2, "frontline": 1},
    "Syndra": {"teamfight": 3, "skirmish": 2, "poke": 2, "side_push": 1, "pick": 3, "frontline": 0},
    "Taliyah": {"teamfight": 3, "skirmish": 3, "poke": 2, "side_push": 2, "pick": 3, "frontline": 0},
    "Tristana": {"teamfight": 2, "skirmish": 2, "poke": 0, "side_push": 3, "pick": 1, "frontline": 0},
    "Viktor": {"teamfight": 3, "skirmish": 1, "poke": 2, "side_push": 1, "pick": 1, "frontline": 0},
    "Yone": {"teamfight": 3, "skirmish": 3, "poke": 0, "side_push": 3, "pick": 2, "frontline": 1},
    "Zoe": {"teamfight": 1, "skirmish": 2, "poke": 3, "side_push": 1, "pick": 3, "frontline": 0},

    # Bot (ADC)
    "Aphelios": {"teamfight": 3, "skirmish": 1, "poke": 1, "side_push": 0, "pick": 2, "frontline": 0},
    "Ashe": {"teamfight": 2, "skirmish": 2, "poke": 2, "side_push": 0, "pick": 3, "frontline": 0},
    "Caitlyn": {"teamfight": 2, "skirmish": 1, "poke": 3, "side_push": 1, "pick": 2, "frontline": 0},
    "Ezreal": {"teamfight": 2, "skirmish": 2, "poke": 3, "side_push": 1, "pick": 1, "frontline": 0},
    "Jhin": {"teamfight": 2, "skirmish": 2, "poke": 2, "side_push": 0, "pick": 3, "frontline": 0},
    "Jinx": {"teamfight": 3, "skirmish": 1, "poke": 1, "side_push": 0, "pick": 1, "frontline": 0},
    "Kai'Sa": {"teamfight": 3, "skirmish": 3, "poke": 2, "side_push": 1, "pick": 2, "frontline": 0},
    "Kalista": {"teamfight": 2, "skirmish": 3, "poke": 0, "side_push": 0, "pick": 2, "frontline": 0},
    "Lucian": {"teamfight": 2, "skirmish": 3, "poke": 0, "side_push": 1, "pick": 1, "frontline": 0},
    "Miss Fortune": {"teamfight": 3, "skirmish": 1, "poke": 2, "side_push": 0, "pick": 1, "frontline": 0},
    "Samira": {"teamfight": 3, "skirmish": 3, "poke": 0, "side_push": 0, "pick": 1, "frontline": 0},
    "Varus": {"teamfight": 2, "skirmish": 2, "poke": 3, "side_push": 0, "pick": 2, "frontline": 0},
    "Xayah": {"teamfight": 3, "skirmish": 2, "poke": 0, "side_push": 0, "pick": 2, "frontline": 0},
    "Ziggs": {"teamfight": 3, "skirmish": 1, "poke": 3, "side_push": 1, "pick": 1, "frontline": 0},

    # Support
    "Alistar": {"teamfight": 3, "skirmish": 2, "poke": 0, "side_push": 0, "pick": 2, "frontline": 3},
    "Bard": {"teamfight": 2, "skirmish": 3, "poke": 1, "side_push": 1, "pick": 3, "frontline": 0},
    "Blitzcrank": {"teamfight": 1, "skirmish": 2, "poke": 0, "side_push": 0, "pick": 3, "frontline": 2},
    "Braum": {"teamfight": 3, "skirmish": 2, "poke": 0, "side_push": 0, "pick": 1, "frontline": 3},
    "Karma": {"teamfight": 2, "skirmish": 3, "poke": 2, "side_push": 0, "pick": 1, "frontline": 0},
    "Leona": {"teamfight": 3, "skirmish": 2, "poke": 0, "side_push": 0, "pick": 3, "frontline": 3},
    "Lulu": {"teamfight": 3, "skirmish": 2, "poke": 1, "side_push": 0, "pick": 1, "frontline": 0},
    "Nami": {"teamfight": 3, "skirmish": 2, "poke": 1, "side_push": 0, "pick": 2, "frontline": 0},
    "Nautilus": {"teamfight": 3, "skirmish": 2, "poke": 0, "side_push": 0, "pick": 3, "frontline": 3},
    "Rakan": {"teamfight": 3, "skirmish": 3, "poke": 0, "side_push": 0, "pick": 3, "frontline": 1},
    "Rell": {"teamfight": 3, "skirmish": 2, "poke": 0, "side_push": 0, "pick": 2, "frontline": 3},
    "Renata Glasc": {"teamfight": 3, "skirmish": 2, "poke": 0, "side_push": 0, "pick": 2, "frontline": 0},
    "Tahm Kench": {"teamfight": 2, "skirmish": 2, "poke": 0, "side_push": 1, "pick": 2, "frontline": 3},
    "Thresh": {"teamfight": 2, "skirmish": 3, "poke": 0, "side_push": 0, "pick": 3, "frontline": 2},
}


@dataclass
class TurnInfo:
    """Detailed metadata for the current turn in the draft."""
    turn: int
    total: int
    action: str
    side: str
    n: int
    phase: str
    complete: bool

    def to_dict(self) -> dict:
        return {
            "turn": self.turn,
            "total": self.total,
            "action": self.action,
            "side": self.side,
            "n": self.n,
            "phase": self.phase,
            "complete": self.complete,
        }


class DraftEngine:
    """Encapsulates competitive snake draft rules, turn progression, and recommendations."""

    @staticmethod
    def other_side(side: str) -> str:
        return "Red" if side == "Blue" else "Blue"

    @classmethod
    def slot_plan(cls, first_side: str) -> list[tuple[str, str, int]]:
        """20 (action, side, n) slots. n is ban1–5 / pick1–5 on that team."""
        f, s = first_side, cls.other_side(first_side)
        return [
            ("ban", f, 1), ("ban", s, 1), ("ban", f, 2), ("ban", s, 2), ("ban", f, 3), ("ban", s, 3),
            ("pick", f, 1), ("pick", s, 1), ("pick", s, 2), ("pick", f, 2), ("pick", f, 3), ("pick", s, 3),
            ("ban", s, 4), ("ban", f, 4), ("ban", s, 5), ("ban", f, 5),
            ("pick", s, 4), ("pick", f, 4), ("pick", f, 5), ("pick", s, 5),
        ]

    @staticmethod
    def slot_key(action: str, side: str, n: int) -> str:
        """Maps ('ban', 'Blue', 1) -> 'bb1', ('pick', 'Red', 3) -> 'rp3'."""
        prefix = ("b" if side == "Blue" else "r") + ("b" if action == "ban" else "p")
        return f"{prefix}{n}"

    @classmethod
    def first_pick_side(cls, blue: dict, red: dict) -> str:
        if cls._truthy(red.get("firstPick")):
            return "Red"
        return "Blue"

    @classmethod
    def reconstruct_sequence(cls, blue: dict, red: dict) -> list[tuple[str, str, str]]:
        teams = {"Blue": blue, "Red": red}
        seq = []
        for action, side, n in cls.slot_plan(cls.first_pick_side(blue, red)):
            seq.append((action, side, cls._champ(teams[side], action, n)))
        return seq

    @classmethod
    def next_open_slot(cls, first_side: str, blue: dict, red: dict) -> tuple[str, str, int] | None:
        teams = {"Blue": blue, "Red": red}
        for action, side, n in cls.slot_plan(first_side):
            if not cls._champ(teams[side], action, n):
                return action, side, n
        return None

    @classmethod
    def current_turn_info(cls, first_side: str, blue: dict, red: dict) -> dict:
        """Returns turn number (1-20), phase, side, action, and completion status."""
        teams = {"Blue": blue, "Red": red}
        plan = cls.slot_plan(first_side)
        for idx, (action, side, n) in enumerate(plan, 1):
            if not cls._champ(teams[side], action, n):
                if action == "ban":
                    phase = "Phase 1: Bans" if idx <= 6 else "Phase 2: Bans"
                else:
                    phase = "Phase 1: Picks" if idx <= 12 else "Phase 2: Picks"
                return TurnInfo(
                    turn=idx,
                    total=len(plan),
                    action=action,
                    side=side,
                    n=n,
                    phase=phase,
                    complete=False,
                ).to_dict()
        return TurnInfo(
            turn=len(plan),
            total=len(plan),
            action="",
            side="",
            n=0,
            phase="Draft Complete",
            complete=True,
        ).to_dict()

    @staticmethod
    def available_champions(
        all_champs: list[str],
        taken: set[str],
        current: str | None = None,
    ) -> list[str]:
        """Returns champions not in taken, keeping `current` so an active selectbox stays valid."""
        return [c for c in all_champs if c not in taken or c == current]

    @staticmethod
    def open_roles_for_team(
        team_picks: list[str],
        champ_roles: dict[str, tuple[str, ...]],
    ) -> set[str]:
        """Returns the set of roles still unfilled on a team, accounting for multi-role flex picks."""
        known_picks = [
            tuple(r for r in champ_roles.get(c, ()) if r in ALL_ROLES)
            for c in team_picks
            if c and champ_roles.get(c)
        ]
        if not known_picks:
            return set(ALL_ROLES)

        best_size = 0
        assignments: list[set[str]] = []

        def _dfs(idx: int, used: set[str]) -> None:
            nonlocal best_size
            if idx == len(known_picks):
                sz = len(used)
                if sz > best_size:
                    best_size = sz
                    assignments.clear()
                    assignments.append(set(used))
                elif sz == best_size and sz > 0:
                    assignments.append(set(used))
                return

            placed = False
            for r in known_picks[idx]:
                if r not in used:
                    placed = True
                    used.add(r)
                    _dfs(idx + 1, used)
                    used.remove(r)
            if not placed:
                _dfs(idx + 1, used)

        _dfs(0, set())
        if not assignments:
            return set(ALL_ROLES)

        open_set: set[str] = set()
        for used in assignments:
            open_set.update(set(ALL_ROLES) - used)
        return open_set

    @classmethod
    def target_open_roles(
        cls,
        action: str,
        side: str,
        blue: dict,
        red: dict,
        champ_roles: dict[str, tuple[str, ...]],
    ) -> set[str]:
        """Returns open roles: picking team's roles on pick turn; opponent's roles on ban turn."""
        target_side = side if action == "pick" else cls.other_side(side)
        target_team = blue if target_side == "Blue" else red
        team_picks = [
            cls._champ(target_team, "pick", i)
            for i in range(1, 6)
            if cls._champ(target_team, "pick", i)
        ]
        return cls.open_roles_for_team(team_picks, champ_roles)

    @staticmethod
    def assign_team_roles(
        team_picks: list[str],
        champ_roles: dict[str, tuple[str, ...]],
    ) -> list[tuple[str, str]]:
        """Assigns team picks to (TOP, JG, MID, ADC, SUP) in top-down order using maximum bipartite matching."""
        roles_order = [r[0] for r in ROLE_DISPLAY_ORDER]
        label_map = dict(ROLE_DISPLAY_ORDER)
        picks = [p for p in team_picks if p]

        if not picks:
            return [(label_map[r], "") for r in roles_order]

        padded_picks = list(picks) + [""] * (5 - len(picks))
        best_assignment = None
        best_score = (-1, -1)

        unique_perms = sorted(set(itertools.permutations(padded_picks)))

        for perm in unique_perms:
            matched_count = 0
            weight_score = 0
            for r_idx, c in enumerate(perm):
                if not c:
                    continue
                croles = champ_roles.get(c, ())
                if roles_order[r_idx] in croles:
                    matched_count += 1
                    pos = croles.index(roles_order[r_idx])
                    weight_score += max(1, 10 - pos)
            score = (matched_count, weight_score)
            if score > best_score:
                best_score = score
                best_assignment = perm

        if not best_assignment:
            best_assignment = tuple(padded_picks)

        return [(label_map[roles_order[i]], best_assignment[i]) for i in range(5)]

    @classmethod
    def duplicate_champions(cls, blue: dict, red: dict) -> list[str]:
        seen: dict[str, int] = {}
        for team in (blue, red):
            for action in ("ban", "pick"):
                for n in range(1, 6):
                    c = cls._champ(team, action, n)
                    if c:
                        seen[c] = seen.get(c, 0) + 1
        return sorted(c for c, count in seen.items() if count > 1)

    @classmethod
    def first_pick_rates(cls, drafts: pd.DataFrame) -> pd.Series:
        fp = drafts[drafts["firstPick"].map(cls._truthy)]
        if fp.empty:
            return pd.Series(dtype=float)
        return fp["pick1"].dropna().value_counts(normalize=True)

    @classmethod
    def suggest_next(
        cls,
        taken: set[str],
        stats: pd.DataFrame,
        *,
        first_pick: bool = False,
        first_pick_rate: pd.Series | None = None,
        open_roles: set[str] | None = None,
        champ_roles: dict[str, tuple[str, ...]] | None = None,
        n: int = 5,
        show_presence: bool = True,
        action: str = "pick",
        side: str = "Blue",
        ally_picks: list[str] | None = None,
        enemy_picks: list[str] | None = None,
    ) -> list[tuple[str, float, str]]:
        pool = stats[~stats["champion"].isin(taken)].copy()
        if pool.empty:
            return []

        if open_roles is not None and champ_roles:
            def _fits(c: str) -> bool:
                roles = champ_roles.get(c)
                if not roles:
                    return True
                return bool(set(roles) & open_roles)

            pool = pool[pool["champion"].map(_fits)]
            if pool.empty:
                return []

        from core.matchup_engine import KNOWN_COUNTERS, KNOWN_SYNERGIES
        from core.ml_engine import MLEngine

        clean_allies = [a for a in (ally_picks or []) if a]
        clean_enemies = [e for e in (enemy_picks or []) if e]

        use_fp = first_pick and first_pick_rate is not None and len(first_pick_rate)
        if use_fp:
            pool["base_score"] = pool["champion"].map(first_pick_rate).fillna(0.0)
            label = "first-pick rate"
        else:
            pool["base_score"] = pool["presence"]
            label = "presence"

        has_wr = "winrate" in pool.columns
        has_games = "games_played" in pool.columns
        has_bans = "bans" in pool.columns

        scored_candidates = []
        for r in pool.itertuples():
            c_name = r.champion
            base_s = float(getattr(r, "base_score", 0.0) or 0.0)
            pres_val = float(getattr(r, "presence", 0.0) or 0.0)
            wr_val = getattr(r, "winrate", None) if has_wr else None
            games = int(getattr(r, "games_played", 0)) if has_games else 0
            bans = int(getattr(r, "bans", 0)) if has_bans else 0

            score = base_s
            dynamic_reasons = []

            if action == "pick":
                # 1. Counter bonus vs enemy picks
                for ep in clean_enemies:
                    if c_name in KNOWN_COUNTERS and ep in KNOWN_COUNTERS[c_name]:
                        strength, lbl, _ = KNOWN_COUNTERS[c_name][ep]
                        score += 0.20 * (strength / 3.0)
                        dynamic_reasons.append(f"Counters {ep} ({lbl})")
                    else:
                        m = MLEngine.get_empirical_lane_matchup(c_name, ep, "mid") if MLEngine.is_available() else None
                        if m and m.get("blue_champ") == c_name and m.get("blue_winrate", 0.5) >= 0.53:
                            score += (m["blue_winrate"] - 0.50) * 0.5
                            dynamic_reasons.append(f"Counters {ep} ({int(round(m['blue_winrate']*100))}% WR)")
                    # Enemy counters candidate
                    if ep in KNOWN_COUNTERS and c_name in KNOWN_COUNTERS[ep]:
                        strength, _, _ = KNOWN_COUNTERS[ep][c_name]
                        score -= 0.16 * (strength / 3.0)

                # 2. Synergy bonus with ally picks
                for ap in clean_allies:
                    found_syn = next((s for s in KNOWN_SYNERGIES if {c_name, ap} == {s[0], s[1]}), None)
                    if found_syn:
                        score += 0.22
                        dynamic_reasons.append(f"Duo synergy with {ap}")
                    else:
                        syn = MLEngine.get_empirical_synergy(c_name, ap) if MLEngine.is_available() else None
                        if syn and syn.get("wr_lift", 0) >= 0.02:
                            score += syn["wr_lift"] * 0.7
                            dynamic_reasons.append(f"+{int(round(syn['wr_lift']*100))}% WR lift with {ap}")

                # 3. Composition balance
                if clean_allies and len(clean_allies) >= 2:
                    ally_front = sum(TACTICAL_PROFILES.get(a, {}).get("frontline", 0) for a in clean_allies)
                    c_front = TACTICAL_PROFILES.get(c_name, {}).get("frontline", 0)
                    if ally_front == 0 and c_front >= 2:
                        score += 0.14
                        dynamic_reasons.append("Essential frontline")

            elif action == "ban":
                for ep in clean_enemies:
                    found_syn = next((s for s in KNOWN_SYNERGIES if {c_name, ep} == {s[0], s[1]}), None)
                    if found_syn:
                        score += 0.22
                        dynamic_reasons.append(f"Deny {ep} combo")
                for ap in clean_allies:
                    if c_name in KNOWN_COUNTERS and ap in KNOWN_COUNTERS[c_name]:
                        score += 0.24
                        dynamic_reasons.append(f"Protects {ap} matchup")

            best_dyn = dynamic_reasons[0] if dynamic_reasons else None
            if show_presence:
                if use_fp:
                    reason = f"{base_s:.0%} {label}"
                elif best_dyn:
                    reason = f"{best_dyn} · {pres_val:.0%} presence"
                else:
                    reason = f"{pres_val:.0%} presence"
                if wr_val is not None and not pd.isna(wr_val):
                    reason = f"{reason} · {float(wr_val):.0%} WR"
            else:
                parts = []
                if best_dyn:
                    parts.append(best_dyn)
                elif use_fp:
                    parts.append(f"{base_s:.0%} 1st pick")
                if wr_val is not None and not pd.isna(wr_val):
                    parts.append(f"{float(wr_val):.0%} WR")
                    if games > 0 and not best_dyn:
                        parts.append(f"{games}g")
                elif bans > 0 and not best_dyn:
                    parts.append(f"{bans} bans")
                reason = " · ".join(parts) if parts else f"{pres_val:.0%} presence"

            scored_candidates.append((c_name, score, reason))

        scored_candidates.sort(key=lambda x: (x[1], x[0]), reverse=True)
        return scored_candidates[:n]

    @classmethod
    def analyze_completed_draft(
        cls,
        blue_picks: list[str],
        red_picks: list[str],
        stats_df: pd.DataFrame | None = None,
        champ_roles: dict[str, tuple[str, ...]] | None = None,
        blue_roles: dict[str, str] | None = None,
        red_roles: dict[str, str] | None = None,
    ) -> dict:
        """Analyzes a completed 5v5 draft head-to-head: mutually exclusive tactical profiles,
        role-slot fitness penalties, active lane matchup counters, and dynamic win probability.
        """
        from core.matchup_engine import MatchupEngine, KNOWN_COUNTERS
        champ_roles = champ_roles or {}

        def _get_champ_stats(champ: str) -> dict:
            if stats_df is not None and not stats_df.empty and "champion" in stats_df.columns:
                sub = stats_df[stats_df["champion"] == champ]
                if not sub.empty:
                    row = sub.iloc[0]
                    return {
                        "adj_wr": float(row["adj_winrate"]) if "adj_winrate" in row and not pd.isna(row["adj_winrate"]) else (
                            float(row["winrate"]) if "winrate" in row and not pd.isna(row["winrate"]) else 0.50
                        ),
                        "presence": float(row["presence"]) if "presence" in row and not pd.isna(row["presence"]) else 0.15,
                        "gd15": float(row["avg_gd15"]) if "avg_gd15" in row and not pd.isna(row["avg_gd15"]) else 0.0,
                        "dpm": float(row["avg_dpm"]) if "avg_dpm" in row and not pd.isna(row["avg_dpm"]) else 500.0,
                        "kda": float(row["kda"]) if "kda" in row and not pd.isna(row["kda"]) else 3.0,
                    }
            return {"adj_wr": 0.50, "presence": 0.15, "gd15": 0.0, "dpm": 500.0, "kda": 3.0}

        def _get_traits(champ: str) -> dict[str, int]:
            if champ in TACTICAL_PROFILES:
                return dict(TACTICAL_PROFILES[champ])
            roles = champ_roles.get(champ, ())
            primary = roles[0] if roles else "mid"
            defaults = {
                "top": {"teamfight": 2, "skirmish": 2, "poke": 0, "side_push": 2, "pick": 1, "frontline": 2},
                "jng": {"teamfight": 2, "skirmish": 3, "poke": 0, "side_push": 0, "pick": 2, "frontline": 1},
                "mid": {"teamfight": 2, "skirmish": 2, "poke": 2, "side_push": 1, "pick": 2, "frontline": 0},
                "bot": {"teamfight": 3, "skirmish": 1, "poke": 2, "side_push": 0, "pick": 1, "frontline": 0},
                "sup": {"teamfight": 2, "skirmish": 2, "poke": 1, "side_push": 0, "pick": 2, "frontline": 2},
            }
            return dict(defaults.get(primary, defaults["mid"]))

        role_key_map = {"TOP": "top", "JG": "jng", "MID": "mid", "ADC": "bot", "SUP": "sup"}
        role_keys = ["TOP", "JG", "MID", "ADC", "SUP"]

        # Resolve role assignments for both teams
        def _resolve_role_map(picks: list[str], user_roles: dict[str, str] | None) -> dict[str, str]:
            if user_roles and len(user_roles) == 5 and all(r in user_roles for r in role_keys):
                return dict(user_roles)
            assigned = cls.assign_team_roles(picks, champ_roles)
            return {r: c for (_, r), (_, c) in zip(ROLE_DISPLAY_ORDER, assigned)}

        b_map = _resolve_role_map(blue_picks, blue_roles)
        r_map = _resolve_role_map(red_picks, red_roles)

        def _evaluate_slot_fitness(champ: str, assigned_role: str) -> dict:
            expected_key = role_key_map.get(assigned_role)
            known = champ_roles.get(champ, ())
            ext_prof = MatchupEngine.get_extended_profile(champ, champ_roles)

            # Tier 1: Optimal meta role
            if not known or (expected_key in known):
                return {
                    "tier": 1,
                    "classification": "optimal",
                    "wr_penalty": 0.0,
                    "gd_penalty": 0.0,
                    "dpm_mult": 1.0,
                    "trait_mult": 1.0,
                }

            # Tier 2 vs Tier 3 evaluations
            dmg_type = ext_prof.get("damage_type", "AD")
            dpm_val = ext_prof.get("dpm", 500)
            lane_prio = ext_prof.get("lane_prio", 5)
            side_lane = ext_prof.get("side_lane", 5)
            jg_clear_spd = ext_prof.get("jg_clear_speed", 5)

            # Severe Case 3A: Jungle malfunction (no camp clear ability)
            if assigned_role == "JG" and jg_clear_spd <= 5 and "jng" not in known:
                return {
                    "tier": 3,
                    "classification": "severe_jungle_collapse",
                    "wr_penalty": 0.12,
                    "gd_penalty": -450.0,
                    "dpm_mult": 0.35,
                    "trait_mult": 0.35,
                }

            # Severe Case 3B: Bot Carry malfunction (no sustained DPS)
            if assigned_role == "ADC" and ("bot" not in known) and (dmg_type == "Tank" or "sup" in known or dpm_val < 580):
                return {
                    "tier": 3,
                    "classification": "severe_carry_collapse",
                    "wr_penalty": 0.15,
                    "gd_penalty": -420.0,
                    "dpm_mult": 0.35,
                    "trait_mult": 0.35,
                }

            # Severe Case 3C: Solo lane malfunction (pure support placed TOP or MID)
            if assigned_role in ("TOP", "MID") and ("sup" in known) and ("top" not in known and "mid" not in known):
                return {
                    "tier": 3,
                    "classification": "severe_solo_collapse",
                    "wr_penalty": 0.14,
                    "gd_penalty": -420.0,
                    "dpm_mult": 0.40,
                    "trait_mult": 0.40,
                }

            # Severe Case 3D: Support malfunction (gold-starved hypercarry)
            if assigned_role == "SUP" and ("sup" not in known) and ext_prof.get("pick_threat", 5) <= 5 and dmg_type != "Tank":
                return {
                    "tier": 3,
                    "classification": "severe_support_collapse",
                    "wr_penalty": 0.12,
                    "gd_penalty": -300.0,
                    "dpm_mult": 0.40,
                    "trait_mult": 0.40,
                }

            # Severe Case 3E: Marksman placed Top or Mid without solo capability
            if assigned_role in ("TOP", "MID") and ("top" not in known and "mid" not in known) and ("bot" in known and "jng" not in known):
                return {
                    "tier": 3,
                    "classification": "severe_offrole_mismatch",
                    "wr_penalty": 0.12,
                    "gd_penalty": -350.0,
                    "dpm_mult": 0.50,
                    "trait_mult": 0.50,
                }

            # Tier 2: Viable off-meta flex (bruiser jungle, mage bot carry, assassin mid/top)
            return {
                "tier": 2,
                "classification": "viable_flex",
                "wr_penalty": 0.03,
                "gd_penalty": -140.0,
                "dpm_mult": 0.85,
                "trait_mult": 0.85,
            }

        def _evaluate_team_roster(team_map: dict[str, str]) -> dict:
            champ_evals = []
            off_role_alerts = []
            all_axes = ("teamfight", "skirmish", "poke", "side_push", "pick", "frontline")

            for role_name in role_keys:
                c = team_map.get(role_name, "")
                if not c:
                    continue
                raw_s = _get_champ_stats(c)
                raw_t = _get_traits(c)
                fitness = _evaluate_slot_fitness(c, role_name)

                eff_wr = max(0.20, raw_s["adj_wr"] - fitness["wr_penalty"])
                eff_gd15 = raw_s["gd15"] + fitness["gd_penalty"]
                eff_dpm = raw_s["dpm"] * fitness["dpm_mult"]
                eff_traits = {ax: int(round(raw_t.get(ax, 0) * fitness["trait_mult"])) for ax in all_axes}

                if fitness["tier"] > 1:
                    off_role_alerts.append((c, role_name, fitness["classification"]))

                champ_evals.append({
                    "champion": c,
                    "role": role_name,
                    "fitness": fitness,
                    "raw_stats": raw_s,
                    "eff_wr": eff_wr,
                    "presence": raw_s["presence"],
                    "eff_gd15": eff_gd15,
                    "eff_dpm": eff_dpm,
                    "eff_traits": eff_traits,
                })

            n = max(len(champ_evals), 1)
            avg_wr = sum(ce["eff_wr"] for ce in champ_evals) / n
            avg_pres = sum(ce["presence"] for ce in champ_evals) / n
            total_gd15 = sum(ce["eff_gd15"] for ce in champ_evals)
            avg_dpm = sum(ce["eff_dpm"] for ce in champ_evals) / n
            scores = {ax: sum(ce["eff_traits"].get(ax, 0) for ce in champ_evals) for ax in all_axes}

            return {
                "champ_evals": champ_evals,
                "off_role_alerts": off_role_alerts,
                "avg_wr": avg_wr,
                "avg_pres": avg_pres,
                "total_gd15": total_gd15,
                "avg_dpm": avg_dpm,
                "scores": scores,
            }

        b_eval = _evaluate_team_roster(b_map)
        r_eval = _evaluate_team_roster(r_map)

        b_off_roles = [(c, r) for c, r, _ in b_eval["off_role_alerts"]]
        r_off_roles = [(c, r) for c, r, _ in r_eval["off_role_alerts"]]

        # ── Active Lane-by-Lane Matchup & Jungle Tempo Delta ──
        lane_counter_weight = 0.0
        jg_tempo_delta = 0.0

        for r_name in role_keys:
            bc = b_map.get(r_name, "")
            rc = r_map.get(r_name, "")
            if not bc or not rc:
                continue

            # Counter check
            if bc in KNOWN_COUNTERS and rc in KNOWN_COUNTERS[bc]:
                str_val = KNOWN_COUNTERS[bc][rc][0]
                lane_counter_weight += (0.015 * str_val)
            if rc in KNOWN_COUNTERS and bc in KNOWN_COUNTERS[rc]:
                str_val = KNOWN_COUNTERS[rc][bc][0]
                lane_counter_weight -= (0.015 * str_val)

            # Jungle clear speed comparison
            if r_name == "JG":
                b_ext = MatchupEngine.get_extended_profile(bc, champ_roles)
                r_ext = MatchupEngine.get_extended_profile(rc, champ_roles)
                b_spd = b_ext.get("jg_clear_speed", 5)
                r_spd = r_ext.get("jg_clear_speed", 5)
                jg_tempo_delta += (b_spd - r_spd) * 0.012

        lane_matchup_delta = lane_counter_weight + jg_tempo_delta

        b_scores = b_eval["scores"]
        r_scores = r_eval["scores"]
        blue_clean = [ce["champion"] for ce in b_eval["champ_evals"]]
        red_clean = [ce["champion"] for ce in r_eval["champ_evals"]]
        b_traits = [ce["eff_traits"] for ce in b_eval["champ_evals"]]
        r_traits = [ce["eff_traits"] for ce in r_eval["champ_evals"]]

        b_wr = b_eval["avg_wr"]
        r_wr = r_eval["avg_wr"]
        b_pres = b_eval["avg_pres"]
        r_pres = r_eval["avg_pres"]
        b_gd15 = b_eval["total_gd15"]
        r_gd15 = r_eval["total_gd15"]
        b_dpm = b_eval["avg_dpm"]
        r_dpm = r_eval["avg_dpm"]

        style_labels = {
            "teamfight": "5v5 Teamfight",
            "skirmish": "Early Skirmish",
            "poke": "Poke & Siege",
            "side_push": "1-3-1 Side Push",
            "pick": "Pick & Catch",
        }
        tactical_axes = ("teamfight", "skirmish", "poke", "side_push", "pick")

        # ── Mutually Exclusive Head-to-Head Styles ("Strong At") ──
        blue_favored: list[str] = []
        red_favored: list[str] = []

        for ax in tactical_axes:
            diff = b_scores[ax] - r_scores[ax]
            if diff > 0:
                blue_favored.append(ax)
            elif diff < 0:
                red_favored.append(ax)
            else:
                b_top_c = max((t.get(ax, 0) for t in b_traits), default=0)
                r_top_c = max((t.get(ax, 0) for t in r_traits), default=0)
                if b_top_c > r_top_c:
                    blue_favored.append(ax)
                elif r_top_c > b_top_c:
                    red_favored.append(ax)
                else:
                    b_share = b_scores[ax] / max(sum(b_scores.values()), 1)
                    r_share = r_scores[ax] / max(sum(r_scores.values()), 1)
                    if b_share >= r_share:
                        blue_favored.append(ax)
                    else:
                        red_favored.append(ax)

        blue_favored.sort(key=lambda ax: (b_scores[ax] - r_scores[ax], b_scores[ax]), reverse=True)
        red_favored.sort(key=lambda ax: (r_scores[ax] - b_scores[ax], r_scores[ax]), reverse=True)

        if not blue_favored and red_favored:
            conceded = min(red_favored, key=lambda ax: r_scores[ax] - b_scores[ax])
            red_favored.remove(conceded)
            blue_favored.append(conceded)
        elif not red_favored and blue_favored:
            conceded = min(blue_favored, key=lambda ax: b_scores[ax] - r_scores[ax])
            blue_favored.remove(conceded)
            red_favored.append(conceded)

        blue_styles = [style_labels[ax] for ax in blue_favored[:2]]
        red_styles = [style_labels[ax] for ax in red_favored[:2]]

        if not blue_styles:
            blue_styles = [style_labels[blue_favored[0]]]
        if not red_styles:
            red_styles = [style_labels[red_favored[0]]]

        # ── Mutually Exclusive Key Advantages ──
        b_advantages: list[str] = []
        r_advantages: list[str] = []

        def _format_tactical_adv(side: str, ax: str, picks_list: list[str], traits_list: list[dict], lead_score: int, trail_score: int) -> str:
            contributors = [c for c, t in zip(picks_list, traits_list) if t.get(ax, 0) >= 2]
            c_str = ", ".join(contributors[:3]) if contributors else "Roster composition"
            if ax == "teamfight":
                return f"Superior 5v5 Teamfight: {c_str} provide stronger layered engage and AOE zone control ({lead_score} vs {trail_score})."
            elif ax == "skirmish":
                return f"Early Skirmish Tempo: {c_str} dominate 2v2/3v3 river and objective skirmishes ({lead_score} vs {trail_score})."
            elif ax == "poke":
                return f"Long-Range Siege: {c_str} outrange opponent's frontline ({lead_score} vs {trail_score}), chipping targets before objectives."
            elif ax == "side_push":
                return f"1-3-1 Sidelane Pressure: {c_str} hold superior split-push leverage ({lead_score} vs {trail_score}) to stretch the map."
            elif ax == "pick":
                return f"Pick & Catch Threat: {c_str} offer greater lockdown reach ({lead_score} vs {trail_score}) to isolate and burst priority targets."
            return f"Tactical Advantage in {style_labels.get(ax, ax)} ({lead_score} vs {trail_score})."

        for ax in blue_favored[:2]:
            if b_scores[ax] >= 4 or (b_scores[ax] > r_scores[ax]):
                b_advantages.append(_format_tactical_adv("Blue", ax, blue_clean, b_traits, b_scores[ax], r_scores[ax]))

        for ax in red_favored[:2]:
            if r_scores[ax] >= 4 or (r_scores[ax] > b_scores[ax]):
                r_advantages.append(_format_tactical_adv("Red", ax, red_clean, r_traits, r_scores[ax], b_scores[ax]))

        if b_scores["frontline"] > r_scores["frontline"]:
            b_front_champs = [c for c, t in zip(blue_clean, b_traits) if t.get("frontline", 0) >= 2]
            c_str = ", ".join(b_front_champs[:2]) if b_front_champs else "Frontline"
            b_advantages.append(f"Sturdier Frontline: {c_str} offer superior durability ({b_scores['frontline']} vs {r_scores['frontline']}) to absorb engage.")
        elif r_scores["frontline"] > b_scores["frontline"]:
            r_front_champs = [c for c, t in zip(red_clean, r_traits) if t.get("frontline", 0) >= 2]
            c_str = ", ".join(r_front_champs[:2]) if r_front_champs else "Frontline"
            r_advantages.append(f"Sturdier Frontline: {c_str} offer superior durability ({r_scores['frontline']} vs {b_scores['frontline']}) to absorb engage.")

        gd_diff = b_gd15 - r_gd15
        if gd_diff >= 120:
            b_advantages.append(f"Early Laning Lead: Holds a +{gd_diff:.0f} GD@15 relative laning delta across lanes for early tempo.")
        elif gd_diff <= -120:
            r_advantages.append(f"Early Laning Lead: Holds a +{-gd_diff:.0f} GD@15 relative laning delta across lanes for early tempo.")

        wr_diff = b_wr - r_wr
        if wr_diff >= 0.018:
            b_advantages.append(f"Meta Winrate Delta: Holds a +{wr_diff*100:.1f}% adjusted competitive winrate edge in current pro play.")
        elif wr_diff <= -0.018:
            r_advantages.append(f"Meta Winrate Delta: Holds a +{-wr_diff*100:.1f}% adjusted competitive winrate edge in current pro play.")

        dpm_diff = b_dpm - r_dpm
        if dpm_diff >= 45:
            b_advantages.append(f"Higher Damage Ceiling: Carries average {b_dpm:.0f} DPM (+{dpm_diff:.0f} over opponent) for superior sustained output.")
        elif dpm_diff <= -45:
            r_advantages.append(f"Higher Damage Ceiling: Carries average {r_dpm:.0f} DPM (+{-dpm_diff:.0f} over opponent) for superior sustained output.")

        pres_diff = b_pres - r_pres
        if pres_diff >= 0.08:
            b_advantages.append(f"Draft Priority Edge: Higher average champion presence ({b_pres:.0%} vs {r_pres:.0%}), securing priority meta picks.")
        elif pres_diff <= -0.08:
            r_advantages.append(f"Draft Priority Edge: Higher average champion presence ({r_pres:.0%} vs {b_pres:.0%}), securing priority meta picks.")

        if len(b_advantages) < 2:
            b_advantages.append("Balanced Macro Profile: Flexible win conditions without singular reliance on one lane.")
        if len(r_advantages) < 2:
            r_advantages.append("Adaptive Counter-Engage: Versatile response tools to punish enemy overextension.")

        b_advantages = b_advantages[:3]
        r_advantages = r_advantages[:3]

        # ── Mutually Exclusive Vulnerabilities & Disadvantages ──
        b_disadvantages: list[str] = []
        r_disadvantages: list[str] = []

        if b_off_roles:
            c_str = ", ".join(f"{c} ({r})" for c, r in b_off_roles[:2])
            b_disadvantages.append(f"Off-Role Flexibility Risk: {c_str} placed outside primary competitive role.")
        if r_off_roles:
            c_str = ", ".join(f"{c} ({r})" for c, r in r_off_roles[:2])
            r_disadvantages.append(f"Off-Role Flexibility Risk: {c_str} placed outside primary competitive role.")

        if b_scores["frontline"] < r_scores["frontline"]:
            b_disadvantages.append(f"Frontline Deficit: Trails opponent in durability ({b_scores['frontline']} vs {r_scores['frontline']}), vulnerable to hard engage.")
        elif r_scores["frontline"] < b_scores["frontline"]:
            r_disadvantages.append(f"Frontline Deficit: Trails opponent in durability ({r_scores['frontline']} vs {b_scores['frontline']}), vulnerable to hard engage.")

        if b_gd15 < r_gd15:
            b_disadvantages.append(f"Early Tempo Deficit: Averages a -{r_gd15 - b_gd15:.0f} GD@15 deficit vs opponent, vulnerable to early snowballs.")
        elif r_gd15 < b_gd15:
            r_disadvantages.append(f"Early Tempo Deficit: Averages a -{b_gd15 - r_gd15:.0f} GD@15 deficit vs opponent, vulnerable to early snowballs.")

        if b_scores["poke"] < r_scores["poke"] and r_scores["poke"] >= 4:
            b_disadvantages.append(f"Outranged in Sieges: Trails in range ({b_scores['poke']} vs {r_scores['poke']}), forced to find flank engages.")
        elif r_scores["poke"] < b_scores["poke"] and b_scores["poke"] >= 4:
            r_disadvantages.append(f"Outranged in Sieges: Trails in range ({r_scores['poke']} vs {b_scores['poke']}), forced to find flank engages.")

        if b_scores["side_push"] < r_scores["side_push"] and r_scores["side_push"] >= 4:
            b_disadvantages.append(f"Sidelane Mismatch: Weaker 1-3-1 pressure ({b_scores['side_push']} vs {r_scores['side_push']}), vulnerable to map split.")
        elif r_scores["side_push"] < b_scores["side_push"] and b_scores["side_push"] >= 4:
            r_disadvantages.append(f"Sidelane Mismatch: Weaker 1-3-1 pressure ({r_scores['side_push']} vs {b_scores['side_push']}), vulnerable to map split.")

        if b_scores["pick"] < r_scores["pick"]:
            b_disadvantages.append(f"Lower Catch Reach: Lacks targeted pick tools ({b_scores['pick']} vs {r_scores['pick']}) to punish opponent carries.")
        elif r_scores["pick"] < b_scores["pick"]:
            r_disadvantages.append(f"Lower Catch Reach: Lacks targeted pick tools ({r_scores['pick']} vs {b_scores['pick']}) to punish opponent carries.")

        if b_dpm < r_dpm:
            b_disadvantages.append(f"Damage Output Deficit: Lower sustained DPM (-{r_dpm - b_dpm:.0f} vs opponent); requires quick burst before being out-DPSed.")
        elif r_dpm < b_dpm:
            r_disadvantages.append(f"Damage Output Deficit: Lower sustained DPM (-{b_dpm - r_dpm:.0f} vs opponent); requires quick burst before being out-DPSed.")

        if len(b_disadvantages) < 2:
            b_disadvantages.append("Execution Dependent: Requires precise spacing and flank angles to win 5v5 engagements.")
        if len(r_disadvantages) < 2:
            r_disadvantages.append("Cooldown Reliance: Heavily reliant on major teamfight ultimate cooldowns to contest objectives.")

        b_disadvantages = b_disadvantages[:2]
        r_disadvantages = r_disadvantages[:2]

        blue_eval = {
            "picks": blue_clean,
            "identity": " & ".join(blue_styles),
            "styles": blue_styles,
            "scores": b_scores,
            "advantages": b_advantages,
            "disadvantages": b_disadvantages,
            "avg_adj_wr": b_wr,
            "avg_pres": b_pres,
            "total_gd15": b_gd15,
            "avg_dpm": b_dpm,
            "off_roles": b_off_roles,
        }

        red_eval = {
            "picks": red_clean,
            "identity": " & ".join(red_styles),
            "styles": red_styles,
            "scores": r_scores,
            "advantages": r_advantages,
            "disadvantages": r_disadvantages,
            "avg_adj_wr": r_wr,
            "avg_pres": r_pres,
            "total_gd15": r_gd15,
            "avg_dpm": r_dpm,
            "off_roles": r_off_roles,
        }

        # Composite Win Probability (Realistic Dynamic 15% - 85% range)
        wr_delta = blue_eval["avg_adj_wr"] - red_eval["avg_adj_wr"]
        pres_delta = blue_eval["avg_pres"] - red_eval["avg_pres"]
        gd_delta = (blue_eval["total_gd15"] - red_eval["total_gd15"]) / 1500.0
        b_front = 0.05 if blue_eval["scores"]["frontline"] >= 3 else -0.05
        r_front = 0.05 if red_eval["scores"]["frontline"] >= 3 else -0.05
        synergy_diff = b_front - r_front

        delta = (
            (0.45 * wr_delta)
            + (0.15 * pres_delta)
            + (0.15 * gd_delta)
            + (0.15 * synergy_diff)
            + (0.10 * lane_matchup_delta)
        )

        # Check ML model prediction if available
        ml_res = None
        try:
            from core.ml_engine import MLEngine
            if MLEngine.is_available():
                ml_res = MLEngine.predict_draft(b_map, r_map)
        except Exception:
            ml_res = None

        # Direct troll composition & severe off-role penalty
        b_severe = sum(1 for ce in b_eval["champ_evals"] if ce["fitness"]["tier"] == 3)
        r_severe = sum(1 for ce in r_eval["champ_evals"] if ce["fitness"]["tier"] == 3)
        b_tier2 = sum(1 for ce in b_eval["champ_evals"] if ce["fitness"]["tier"] == 2)
        r_tier2 = sum(1 for ce in r_eval["champ_evals"] if ce["fitness"]["tier"] == 2)

        b_struct_pen = 0.0
        r_struct_pen = 0.0
        if b_scores["frontline"] == 0 and r_scores["frontline"] >= 3:
            b_struct_pen += 0.05
        if r_scores["frontline"] == 0 and b_scores["frontline"] >= 3:
            r_struct_pen += 0.05
        if b_dpm < 480 and r_dpm >= 540:
            b_struct_pen += 0.08
        if r_dpm < 480 and b_dpm >= 540:
            r_struct_pen += 0.08

        troll_delta = (
            (r_severe * 0.10 + r_tier2 * 0.035 + r_struct_pen)
            - (b_severe * 0.10 + b_tier2 * 0.035 + b_struct_pen)
        )

        if ml_res is not None:
            # ml_delta is difference from 50%
            ml_delta = ml_res["raw_blue_prob"] - 0.50
            # Blend statistical delta from current patch/league with ML historical baseline
            combined_delta = (0.65 * delta) + (0.35 * ml_delta * 1.5)
            raw_prob = 0.50 + (combined_delta * 1.6) + troll_delta
            blue_pct = int(round(min(max(raw_prob, 0.15), 0.85) * 100))
            red_pct = 100 - blue_pct
        else:
            # Scaled to 15% - 85% bounds so off-role troll drafts decisively flip favored side
            raw_prob = 0.50 + (delta * 1.6) + troll_delta
            blue_pct = int(round(min(max(raw_prob, 0.15), 0.85) * 100))
            red_pct = 100 - blue_pct

        # Dynamic, context-aware verdict explanation
        has_severe_b = any(ce["fitness"]["tier"] == 3 for ce in b_eval["champ_evals"])
        has_severe_r = any(ce["fitness"]["tier"] == 3 for ce in r_eval["champ_evals"])

        if blue_pct >= 53:
            favored = "Blue"
            if has_severe_r:
                r_trolls = [f"{c} {r}" for c, r, _ in r_eval["off_role_alerts"]]
                reason = f"Blue Team is heavily favored ({blue_pct}%) — Red Team's off-role placement ({', '.join(r_trolls[:2])}) compromises lane stability and damage profile."
            else:
                reason = f"Blue Team holds the draft edge with superior {blue_eval['identity'].lower()} synergy and a +{wr_delta*100:.1f}% pro winrate delta."
        elif red_pct >= 53:
            favored = "Red"
            if has_severe_b:
                b_trolls = [f"{c} {r}" for c, r, _ in b_eval["off_role_alerts"]]
                reason = f"Red Team is heavily favored ({red_pct}%) — Blue Team's off-role placement ({', '.join(b_trolls[:2])}) compromises lane stability and damage profile."
            else:
                reason = f"Red Team holds the draft edge with potent {red_eval['identity'].lower()} capabilities and stronger tactical composition balance."
        else:
            favored = "Even"
            reason = f"Evenly matched draft — Blue relies on {blue_eval['identity'].lower()}, while Red contests through {red_eval['identity'].lower()}."

        return {
            "blue": blue_eval,
            "red": red_eval,
            "blue_win_prob": blue_pct,
            "red_win_prob": red_pct,
            "favored_side": favored,
            "verdict_summary": reason,
            "ml_analysis": ml_res,
            "ml_attributions": ml_res["attributions"] if ml_res else {},
            "ml_available": ml_res is not None,
        }

    @classmethod
    def calculate_live_win_probability(
        cls,
        blue_picks: list[str],
        red_picks: list[str],
        stats_df: pd.DataFrame | None = None,
        champ_roles: dict[str, tuple[str, ...]] | None = None,
    ) -> dict:
        """Calculates live mid-draft win probability during picks 1-9.
        Reflects early champion power, counters, synergies, and off-role penalties.
        """
        champ_roles = champ_roles or {}
        b_picks = [p for p in blue_picks if p]
        r_picks = [p for p in red_picks if p]

        if not b_picks and not r_picks:
            return {
                "blue": 0.50,
                "red": 0.50,
                "blue_win_prob": 50,
                "red_win_prob": 50,
                "favored_side": "Even",
                "is_calibrated_ml": False,
            }

        def _stats(c: str) -> dict:
            if stats_df is not None and not stats_df.empty and "champion" in stats_df.columns:
                sub = stats_df[stats_df["champion"] == c]
                if not sub.empty:
                    row = sub.iloc[0]
                    wr = float(row["winrate"]) if "winrate" in row and not pd.isna(row["winrate"]) else 0.50
                    pres = float(row["presence"]) if "presence" in row and not pd.isna(row["presence"]) else 0.15
                    gd = float(row["avg_gd15"]) if "avg_gd15" in row and not pd.isna(row["avg_gd15"]) else 0.0
                    return {"wr": wr, "pres": pres, "gd": gd}
            return {"wr": 0.50, "pres": 0.15, "gd": 0.0}

        b_stat_list = [_stats(c) for c in b_picks]
        r_stat_list = [_stats(c) for c in r_picks]

        b_wr_avg = sum(s["wr"] for s in b_stat_list) / max(len(b_stat_list), 1)
        r_wr_avg = sum(s["wr"] for s in r_stat_list) / max(len(r_stat_list), 1)
        b_pres_avg = sum(s["pres"] for s in b_stat_list) / max(len(b_stat_list), 1)
        r_pres_avg = sum(s["pres"] for s in r_stat_list) / max(len(r_stat_list), 1)
        b_gd_tot = sum(s["gd"] for s in b_stat_list)
        r_gd_tot = sum(s["gd"] for s in r_stat_list)

        from core.matchup_engine import KNOWN_COUNTERS, KNOWN_SYNERGIES

        matchup_delta = 0.0
        for bc in b_picks:
            for rc in r_picks:
                if bc in KNOWN_COUNTERS and rc in KNOWN_COUNTERS[bc]:
                    matchup_delta += 0.03 * KNOWN_COUNTERS[bc][rc][0]
                if rc in KNOWN_COUNTERS and bc in KNOWN_COUNTERS[rc]:
                    matchup_delta -= 0.03 * KNOWN_COUNTERS[rc][bc][0]

        for i in range(len(b_picks)):
            for j in range(i + 1, len(b_picks)):
                if any({b_picks[i], b_picks[j]} == {s[0], s[1]} for s in KNOWN_SYNERGIES):
                    matchup_delta += 0.02
        for i in range(len(r_picks)):
            for j in range(i + 1, len(r_picks)):
                if any({r_picks[i], r_picks[j]} == {s[0], s[1]} for s in KNOWN_SYNERGIES):
                    matchup_delta -= 0.02

        def _role_clash_penalty(picks: list[str]) -> float:
            pen = 0.0
            role_counts: dict[str, int] = {}
            for c in picks:
                croles = champ_roles.get(c, ())
                if len(croles) == 1:
                    r = croles[0]
                    role_counts[r] = role_counts.get(r, 0) + 1
                    if role_counts[r] > 1:
                        pen += 0.08 * (role_counts[r] - 1)
            return pen

        b_clash = _role_clash_penalty(b_picks)
        r_clash = _role_clash_penalty(r_picks)

        wr_delta = b_wr_avg - r_wr_avg
        pres_delta = b_pres_avg - r_pres_avg
        gd_delta = (b_gd_tot - r_gd_tot) / 1000.0

        raw_delta = (
            (0.40 * wr_delta)
            + (0.25 * pres_delta)
            + (0.15 * gd_delta)
            + (0.20 * matchup_delta)
            + (r_clash - b_clash)
        )

        prob = 0.50 + (raw_delta * 1.2)
        clamped_b = float(min(max(prob, 0.20), 0.80))
        b_pct = int(round(clamped_b * 100))
        r_pct = 100 - b_pct
        favored = "Blue" if b_pct >= 53 else ("Red" if r_pct >= 53 else "Even")

        return {
            "blue": clamped_b,
            "red": 1.0 - clamped_b,
            "blue_win_prob": b_pct,
            "red_win_prob": r_pct,
            "favored_side": favored,
            "is_calibrated_ml": False,
        }

    @staticmethod
    def _champ(team: dict, action: str, n: int) -> str:
        val = team.get(f"{action}{n}")
        if val is None or (isinstance(val, float) and pd.isna(val)):
            return ""
        return str(val).strip()

    @staticmethod
    def _truthy(v) -> bool:
        if v is None or (isinstance(v, float) and pd.isna(v)):
            return False
        return v in (1, 1.0, True, "1")


# Module-level convenience functions for backwards compatibility and tests
slot_plan = DraftEngine.slot_plan
slot_key = DraftEngine.slot_key
first_pick_side = DraftEngine.first_pick_side
reconstruct_sequence = DraftEngine.reconstruct_sequence
next_open_slot = DraftEngine.next_open_slot
current_turn_info = DraftEngine.current_turn_info
available_champions = DraftEngine.available_champions
open_roles_for_team = DraftEngine.open_roles_for_team
target_open_roles = DraftEngine.target_open_roles
assign_team_roles = DraftEngine.assign_team_roles
duplicate_champions = DraftEngine.duplicate_champions
first_pick_rates = DraftEngine.first_pick_rates
suggest_next = DraftEngine.suggest_next
analyze_completed_draft = DraftEngine.analyze_completed_draft
calculate_live_win_probability = DraftEngine.calculate_live_win_probability
