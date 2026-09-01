"""Draft sequence + next-action frequency. No Streamlit."""
import pandas as pd

# ponytail: standard first-pick snake; fearless/extra bans need a new plan
def _other(side: str) -> str:
    return "Red" if side == "Blue" else "Blue"


def first_pick_side(blue: dict, red: dict) -> str:
    if _truthy(red.get("firstPick")):
        return "Red"
    return "Blue"


def slot_plan(first_side: str) -> list[tuple[str, str, int]]:
    """20 (action, side, n) slots. n is ban1–5 / pick1–5 on that team."""
    f, s = first_side, _other(first_side)
    return [
        ("ban", f, 1), ("ban", s, 1), ("ban", f, 2), ("ban", s, 2), ("ban", f, 3), ("ban", s, 3),
        ("pick", f, 1), ("pick", s, 1), ("pick", s, 2), ("pick", f, 2), ("pick", f, 3), ("pick", s, 3),
        ("ban", s, 4), ("ban", f, 4), ("ban", s, 5), ("ban", f, 5),
        ("pick", s, 4), ("pick", f, 4), ("pick", f, 5), ("pick", s, 5),
    ]


def reconstruct_sequence(blue: dict, red: dict) -> list[tuple[str, str, str]]:
    teams = {"Blue": blue, "Red": red}
    seq = []
    for action, side, n in slot_plan(first_pick_side(blue, red)):
        seq.append((action, side, _champ(teams[side], action, n)))
    return seq


def next_open_slot(first_side: str, blue: dict, red: dict) -> tuple[str, str, int] | None:
    teams = {"Blue": blue, "Red": red}
    for action, side, n in slot_plan(first_side):
        if not _champ(teams[side], action, n):
            return action, side, n
    return None


def first_pick_rates(drafts: pd.DataFrame) -> pd.Series:
    fp = drafts[drafts["firstPick"].map(_truthy)]
    if fp.empty:
        return pd.Series(dtype=float)
    return fp["pick1"].dropna().value_counts(normalize=True)


def suggest_next(
    taken: set[str],
    stats: pd.DataFrame,
    *,
    first_pick: bool = False,
    first_pick_rate: pd.Series | None = None,
    n: int = 5,
) -> list[tuple[str, float, str]]:
    pool = stats[~stats["champion"].isin(taken)].copy()
    if pool.empty:
        return []
    use_fp = first_pick and first_pick_rate is not None and len(first_pick_rate)
    if use_fp:
        pool["score"] = pool["champion"].map(first_pick_rate).fillna(0.0)
        label = "first-pick rate"
    else:
        pool["score"] = pool["presence"]
        label = "presence"
    top = pool.sort_values(["score", "champion"], ascending=[False, True]).head(n)
    return [
        (r.champion, float(r.score), f"{r.score:.0%} {label}")
        for r in top.itertuples()
    ]


def _champ(team: dict, action: str, n: int) -> str:
    val = team.get(f"{action}{n}")
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return ""
    return str(val).strip()


def _truthy(v) -> bool:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return False
    return v in (1, 1.0, True, "1")
