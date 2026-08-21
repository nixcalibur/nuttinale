"""
Loads Oracle's Elixir pro match data (free CSVs, one file per year) into a
normalized DataFrame of per-player-per-game rows.

Oracle's Elixir doesn't have an API -- download the season CSV by hand from
https://oracleselixir.com/tools/downloads and point this at the file, e.g.:

    python -m ingestion.oracle_elixir --csv data/2026_LoL_esports_match_data.csv

Each row in the source file is one player's stat line for one game, with a
"position" column of 'top'/'jng'/'mid'/'bot'/'sup'/'team' (the 'team' rows are
the aggregate team-level line -- kept separate since they don't have a champion).
"""
import argparse

import pandas as pd

PLAYER_POSITIONS = {"top", "jng", "mid", "bot", "sup"}

# Columns we actually need for a champ pro-stats view. The raw file has 100+
# columns (gold diffs, vision score, etc.) -- trim to keep the DB lean and
# widen this list later if the dashboard needs more.
KEEP_COLUMNS = [
    "gameid", "date", "league", "patch", "side", "position",
    "playername", "teamname", "champion", "result",
    "kills", "deaths", "assists", "damagetochampions", "dpm", "damageshare",
    "golddiffat15", "totalgold", "cspm", "gamelength",
    "ban1", "ban2", "ban3", "ban4", "ban5",
]



def load_data(csv_path: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = pd.read_csv(csv_path, low_memory=False)

    missing = [c for c in KEEP_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"CSV missing columns {missing}")

    # Player stats
    player_rows = df[df["position"].isin(PLAYER_POSITIONS)][KEEP_COLUMNS].copy()
    player_rows["date"] = pd.to_datetime(player_rows["date"])
    player_rows["result"] = player_rows["result"].astype(int)
    player_rows["golddiffat15"] = pd.to_numeric(player_rows["golddiffat15"], errors="coerce").fillna(0)
    player_rows["dpm"] = pd.to_numeric(player_rows["dpm"], errors="coerce").fillna(0)

    # Extract bans (1 row per game/team to avoid duplicates)
    ban_cols = ["ban1", "ban2", "ban3", "ban4", "ban5"]
    team_rows = df[df["position"] == "team"][["gameid", "patch", "league"] + ban_cols].drop_duplicates()
    
    # Melt bans into single column: (gameid, patch, league, champion)
    bans = team_rows.melt(
        id_vars=["gameid", "patch", "league"],
        value_vars=ban_cols,
        value_name="champion"
    ).dropna(subset=["champion"])
    bans = bans[bans["champion"] != ""]

    return player_rows, bans

    df = pd.read_csv(csv_path, low_memory=False)

    missing = [c for c in KEEP_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(
            f"CSV is missing expected columns {missing} -- Oracle's Elixir "
            "occasionally renames columns between seasons, check the header."
        )

    player_rows = df[df["position"].isin(PLAYER_POSITIONS)][KEEP_COLUMNS].copy()
    player_rows["date"] = pd.to_datetime(player_rows["date"])
    player_rows["result"] = player_rows["result"].astype(int)  # 1 = win, 0 = loss
    return player_rows


def champion_pro_summary(player_rows: pd.DataFrame, bans: pd.DataFrame) -> pd.DataFrame:
    """Computes Priority (Presence, Pick Rate, Ban Rate) and Performance (WR, KDA, GD15, DPM)."""
    group_cols = ["patch", "league", "champion"]
    denom_cols = ["patch", "league"]

    total_games = player_rows.groupby(denom_cols)["gameid"].nunique()

    # 1. Pick stats & In-game performance
    picks = (
        player_rows.groupby(group_cols)
        .agg(
            games_played=("gameid", "nunique"),
            wins=("result", "sum"),
            kills=("kills", "sum"),
            deaths=("deaths", "sum"),
            assists=("assists", "sum"),
            avg_dpm=("dpm", "mean"),
            avg_gd15=("golddiffat15", "mean"),
        )
        .reset_index()
    )

    # 2. Ban stats
    ban_counts = (
        bans.groupby(group_cols)["gameid"]
        .nunique()
        .reset_index()
        .rename(columns={"gameid": "bans"})
    )

    # 3. Merge picks and bans
    merged = pd.merge(picks, ban_counts, on=group_cols, how="outer").fillna(0)
    merged["games_played"] = merged["games_played"].astype(int)
    merged["wins"] = merged["wins"].astype(int)
    merged["bans"] = merged["bans"].astype(int)

    # 4. Compute priority & performance metrics
    merged["total_games"] = merged.apply(lambda r: total_games.get((r["patch"], r["league"]), 0), axis=1)
    merged = merged[merged["total_games"] > 0]

    merged["pick_rate"] = merged["games_played"] / merged["total_games"]
    merged["ban_rate"] = merged["bans"] / merged["total_games"]
    merged["presence"] = (merged["games_played"] + merged["bans"]) / merged["total_games"]
    merged["winrate"] = merged.apply(lambda r: r["wins"] / r["games_played"] if r["games_played"] > 0 else 0.0, axis=1)
    merged["kda"] = (merged["kills"] + merged["assists"]) / merged["deaths"].clip(lower=1)

    merged["avg_dpm"] = merged["avg_dpm"].round(1)
    merged["avg_gd15"] = merged["avg_gd15"].round(1)
    merged["kda"] = merged["kda"].round(2)

    return merged.sort_values(["patch", "presence"], ascending=[True, False])

    """
    Pick rate and winrate per champion per patch. By default also splits by
    league (LCK/LEC/LCS/...) since meta differs a lot region to region --
    lumping them together hides that. Pass by_league=False for an
    all-leagues-combined view (adds a league='ALL' row per champion/patch).
    """
    group_cols = ["patch", "champion"] + (["league"] if by_league else [])
    denom_cols = ["patch"] + (["league"] if by_league else [])

    games_per_group = player_rows.groupby(denom_cols)["gameid"].nunique()

    picks = (
        player_rows.groupby(group_cols)
        .agg(games_played=("gameid", "nunique"), wins=("result", "sum"))
        .reset_index()
    )
    picks["winrate"] = picks["wins"] / picks["games_played"]
    picks["pick_rate"] = picks.apply(
        lambda r: r["games_played"] / games_per_group[tuple(r[c] for c in denom_cols)]
        if len(denom_cols) > 1 else r["games_played"] / games_per_group[r[denom_cols[0]]],
        axis=1,
    )
    if not by_league:
        picks["league"] = "ALL"
    return picks.sort_values(["patch", "games_played"], ascending=[True, False])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True, help="Path to Oracle's Elixir season CSV")
    parser.add_argument("--out", default="pro_champion_stats.csv")
    args = parser.parse_args()

    player_rows, bans = load_data(args.csv)
    print(f"Loaded {len(player_rows)} player rows and {len(bans)} bans across {player_rows['gameid'].nunique()} games")

    summary = champion_pro_summary(player_rows, bans)
    summary.to_csv(args.out, index=False)
    print(f"Wrote pro stats to {args.out}")
    print(summary.head(10))

