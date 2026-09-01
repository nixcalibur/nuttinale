"""Pro-play brief cards and rate aggregates. No Streamlit."""
import pandas as pd

from patches import canonical_patch, patch_sort_key

_MIN_GAMES = 3
_SUM_COLS = ["games_played", "wins", "bans", "total_games"]
_MEAN_COLS = ["avg_dpm", "avg_gd15"]


def summarize(df: pd.DataFrame) -> dict:
    return {
        "pro_rows": len(df),
        "pro_champs": int(df["champion"].nunique()) if not df.empty else 0,
        "pro_patches": int(df["patch"].nunique()) if not df.empty else 0,
        "pro_leagues": int(df["league"].nunique()) if not df.empty else 0,
    }


def rates_by_patch(df: pd.DataFrame) -> pd.DataFrame:
    g = (
        df.groupby(["patch", "champion"], as_index=False)
        .agg(games_played=("games_played", "sum"), wins=("wins", "sum"), total_games=("total_games", "sum"))
    )
    g["winrate"] = g["wins"] / g["games_played"].clip(lower=1)
    g["pick_rate"] = g["games_played"] / g["total_games"].clip(lower=1)
    return g.sort_values("patch", key=lambda s: s.map(patch_sort_key))


def _collapse(d: pd.DataFrame) -> pd.DataFrame:
    if d["league"].nunique() <= 1:
        return d
    agg = {c: (c, "sum") for c in _SUM_COLS if c in d.columns}
    agg.update({c: (c, "mean") for c in _MEAN_COLS if c in d.columns})
    out = d.groupby("champion", as_index=False).agg(**agg)
    if {"games_played", "bans", "total_games"} <= set(out.columns):
        out["presence"] = (out["games_played"] + out["bans"]) / out["total_games"].clip(lower=1)
    if {"wins", "games_played"} <= set(out.columns):
        out["winrate"] = out["wins"] / out["games_played"].clip(lower=1)
    return out


def generate_pro_play_brief(df: pd.DataFrame) -> list[dict]:
    """Each item: {icon, label, chips: [(champion, stat_text, league)], note}"""
    if df.empty:
        return []

    df = df.copy()
    df["patch"] = df["patch"].map(canonical_patch)
    patches = sorted(df["patch"].unique(), key=patch_sort_key, reverse=True)
    latest_patch = patches[0]
    latest_df = _collapse(df[df["patch"] == latest_patch])
    prev_df = _collapse(df[df["patch"] == patches[1]]) if len(patches) > 1 else None
    brief = []

    if not latest_df.empty:
        top_3 = latest_df.sort_values(by="presence", ascending=False).head(3)
        brief.append(dict(
            icon="🔥", label="Priority Picks",
            chips=[(r["champion"], f"{r['presence']:.0%}", r.get("league", "ALL")) for _, r in top_3.iterrows()],
            note=f"highest presence in patch {latest_patch}",
        ))

    if prev_df is not None and not latest_df.empty:
        merge_on = ["champion"] + (["league"] if "league" in latest_df.columns else [])
        joined = pd.merge(latest_df, prev_df, on=merge_on, suffixes=("_latest", "_prev"))
        joined["presence_diff"] = joined["presence_latest"] - joined["presence_prev"]
        rising = joined.sort_values(by="presence_diff", ascending=False).head(3)
        rising = rising[rising["presence_diff"] > 0.05]
        if not rising.empty:
            brief.append(dict(
                icon="📈", label="Rising Champions",
                chips=[(r["champion"], f"{r['presence_prev']:.0%} → {r['presence_latest']:.0%}", r.get("league", "ALL")) for _, r in rising.iterrows()],
                note=f"presence gain from {patches[1]} to {latest_patch}",
            ))

    if not latest_df.empty:
        high = latest_df[(latest_df["presence"] >= 0.35) & (latest_df["games_played"] >= _MIN_GAMES)]
        if not high.empty:
            top_3_mb = high.sort_values(by="winrate", ascending=False).head(3)
            brief.append(dict(
                icon="🚫", label="Must-Ban / High Impact",
                chips=[(r["champion"], f"{r['winrate']:.0%} WR", r.get("league", "ALL")) for _, r in top_3_mb.iterrows()],
                note="25%+ presence, winning games",
            ))

    if not latest_df.empty:
        top_3_dpm = latest_df.sort_values(by="avg_dpm", ascending=False).head(3)
        brief.append(dict(
            icon="⚔️", label="Top Damage Dealers",
            chips=[(r["champion"], f"{r['avg_dpm']:.0f} DPM", r.get("league", "ALL")) for _, r in top_3_dpm.iterrows()],
            note=f"highest damage per minute in patch {latest_patch}",
        ))

    # pocket = latest_df[
    #     (latest_df["games_played"] >= _MIN_GAMES)
    #     & (latest_df["winrate"] >= 0.60)
    #     & (latest_df["presence"] <= 0.25)
    # ].sort_values(by="winrate", ascending=False).head(3)
    # if not pocket.empty:
    #     brief.append(dict(
    #         icon="💎", label="Pocket Punishers",
    #         chips=[(r["champion"], f"{r['winrate']:.0%} WR · {r['games_played']}g", r.get("league", "ALL")) for _, r in pocket.iterrows()],
    #         note="low presence, high win rate — hidden counterpicks",
    #     ))
    return brief
