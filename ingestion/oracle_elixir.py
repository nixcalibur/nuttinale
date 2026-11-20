"""
Loads Oracle's Elixir pro match data into normalized DataFrames of player rows, drafts, and summary stats.

Usage:
    python -m ingestion.oracle_elixir --csv data/2026_LoL_esports_match_data.csv
"""
import argparse
import pandas as pd

from core.patches import canonical_patch

PLAYER_POSITIONS = {"top", "jng", "mid", "bot", "sup"}

KEEP_COLUMNS = [
    "gameid", "date", "league", "patch", "side", "position",
    "playername", "teamname", "champion", "result",
    "kills", "deaths", "assists", "damagetochampions", "dpm", "damageshare",
    "golddiffat15", "totalgold", "cspm", "gamelength",
    "ban1", "ban2", "ban3", "ban4", "ban5",
    "pick1", "pick2", "pick3", "pick4", "pick5",
]

DRAFT_COLS = [
    "gameid", "league", "patch", "date", "split", "playoffs", "game",
    "side", "teamname", "firstPick",
    "ban1", "ban2", "ban3", "ban4", "ban5",
    "pick1", "pick2", "pick3", "pick4", "pick5", "result",
]


class OracleElixirProcessor:
    """Parses and computes tournament priority and performance metrics from Oracle's Elixir match data."""

    @classmethod
    def load_data(cls, csv_path: str) -> tuple[pd.DataFrame, pd.DataFrame]:
        df = pd.read_csv(csv_path, low_memory=False)

        missing = [c for c in KEEP_COLUMNS if c not in df.columns]
        if missing:
            raise ValueError(f"CSV missing columns {missing}")

        player_rows = df[df["position"].isin(PLAYER_POSITIONS)][KEEP_COLUMNS].copy()
        player_rows["date"] = pd.to_datetime(player_rows["date"])
        player_rows["result"] = player_rows["result"].astype(int)
        player_rows["patch"] = player_rows["patch"].map(canonical_patch)
        player_rows["golddiffat15"] = pd.to_numeric(player_rows["golddiffat15"], errors="coerce").fillna(0)
        player_rows["dpm"] = pd.to_numeric(player_rows["dpm"], errors="coerce").fillna(0)

        ban_cols = ["ban1", "ban2", "ban3", "ban4", "ban5"]
        team_rows = df[df["position"] == "team"][["gameid", "patch", "league"] + ban_cols].drop_duplicates()
        team_rows["patch"] = team_rows["patch"].map(canonical_patch)

        bans = team_rows.melt(
            id_vars=["gameid", "patch", "league"],
            value_vars=ban_cols,
            value_name="champion",
        ).dropna(subset=["champion"])
        bans = bans[bans["champion"] != ""]

        return player_rows, bans

    @classmethod
    def load_drafts(cls, csv_path: str) -> pd.DataFrame:
        df = pd.read_csv(csv_path, usecols=DRAFT_COLS + ["position"], low_memory=False)
        teams = df[df["position"] == "team"][DRAFT_COLS].drop_duplicates()
        teams["patch"] = teams["patch"].map(canonical_patch)
        return teams.reset_index(drop=True)

    @classmethod
    def compute_champion_roles(
        cls,
        player_rows: pd.DataFrame,
        min_share: float = 0.15,
        min_games: int = 5,
    ) -> dict[str, tuple[str, ...]]:
        """Determines viable pro roles for each champion (primary role + secondary roles with >= 15% share and >= 5 games)."""
        p = player_rows[player_rows["position"].isin(PLAYER_POSITIONS)]
        if p.empty:
            return {}
        counts = p.groupby(["champion", "position"]).size().unstack(fill_value=0)
        totals = counts.sum(axis=1)
        shares = counts.div(totals, axis=0)

        champ_roles = {}
        for ch in counts.index:
            c_row = counts.loc[ch]
            s_row = shares.loc[ch]
            ordered = c_row.sort_values(ascending=False)
            primary = ordered.index[0]
            roles = [primary]
            for pos in ordered.index[1:]:
                if s_row[pos] >= min_share and c_row[pos] >= min_games:
                    roles.append(pos)
            champ_roles[ch] = tuple(roles)
        return champ_roles

    @classmethod
    def champion_pro_summary(cls, player_rows: pd.DataFrame, bans: pd.DataFrame) -> pd.DataFrame:
        """Computes Priority (Presence, Pick Rate, Ban Rate) and Performance (WR, KDA, GD15, DPM)."""
        group_cols = ["patch", "league", "champion"]
        denom_cols = ["patch", "league"]

        total_games = player_rows.groupby(denom_cols)["gameid"].nunique()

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

        ban_counts = (
            bans.groupby(group_cols)["gameid"]
            .nunique()
            .reset_index()
            .rename(columns={"gameid": "bans"})
        )

        merged = pd.merge(picks, ban_counts, on=group_cols, how="outer").fillna(0)
        merged["games_played"] = merged["games_played"].astype(int)
        merged["wins"] = merged["wins"].astype(int)
        merged["bans"] = merged["bans"].astype(int)

        merged["total_games"] = merged.apply(lambda r: total_games.get((r["patch"], r["league"]), 0), axis=1)
        merged = merged[merged["total_games"] > 0]

        merged["pick_rate"] = merged["games_played"] / merged["total_games"]
        merged["ban_rate"] = merged["bans"] / merged["total_games"]
        merged["presence"] = (merged["games_played"] + merged["bans"]) / merged["total_games"]
        merged["winrate"] = merged.apply(lambda r: r["wins"] / r["games_played"] if r["games_played"] > 0 else 0.0, axis=1)
        merged["kda"] = (merged["kills"] + merged["assists"]) / merged["deaths"].clip(lower=1)

        PRIOR_GAMES = 20
        merged["adj_winrate"] = (
            (merged["wins"] + PRIOR_GAMES * 0.5) / (merged["games_played"] + PRIOR_GAMES)
        ).round(4)

        merged["avg_dpm"] = merged["avg_dpm"].round(1)
        merged["avg_gd15"] = merged["avg_gd15"].round(1)
        merged["kda"] = merged["kda"].round(2)

        roles_map = cls.compute_champion_roles(player_rows)
        merged["roles"] = merged["champion"].map(lambda c: ",".join(roles_map.get(c, ())))

        return merged.sort_values(["patch", "presence"], ascending=[True, False])

    @classmethod
    def load_multiple_csvs(cls, csv_paths: list[str]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """Loads and concatenates player rows, bans, and drafts across multiple Oracle's Elixir CSVs."""
        all_players = []
        all_bans = []
        all_drafts = []
        for path in csv_paths:
            p, b = cls.load_data(path)
            d = cls.load_drafts(path)
            all_players.append(p)
            all_bans.append(b)
            all_drafts.append(d)

        merged_players = pd.concat(all_players, ignore_index=True).drop_duplicates(
            subset=["gameid", "side", "position", "champion"]
        )
        merged_bans = pd.concat(all_bans, ignore_index=True).drop_duplicates(
            subset=["gameid", "patch", "league", "champion"]
        )
        merged_drafts = pd.concat(all_drafts, ignore_index=True).drop_duplicates(
            subset=["gameid", "side"]
        )
        return merged_players, merged_bans, merged_drafts

    GAMES_COLUMNS = [
        "date", "league", "patch", "gameid", "side", "teamname",
        "playername", "position", "champion", "opponent_team",
        "result", "kills", "deaths", "assists",
    ]

    @classmethod
    def build_games_table(cls, player_rows: pd.DataFrame) -> pd.DataFrame:
        """Builds a slim per-player-game table with opponent_team for champion detail recent games."""
        if player_rows.empty:
            return pd.DataFrame(columns=cls.GAMES_COLUMNS)

        df = player_rows.copy()
        side_teams = (
            df[["gameid", "side", "teamname"]]
            .dropna(subset=["gameid", "side", "teamname"])
            .drop_duplicates(subset=["gameid", "side"])
        )
        opp_lookup = side_teams.copy()
        opp_lookup["side"] = opp_lookup["side"].map(
            lambda s: "Red" if str(s).strip().lower() == "blue" else "Blue"
        )
        opp_lookup = opp_lookup.rename(columns={"teamname": "opponent_team"})

        df = df.merge(opp_lookup, on=["gameid", "side"], how="left")
        df["opponent_team"] = df["opponent_team"].fillna("")

        if pd.api.types.is_datetime64_any_dtype(df["date"]):
            df["date"] = df["date"].dt.strftime("%Y-%m-%d %H:%M:%S")
        else:
            df["date"] = df["date"].astype(str)

        for col in ("result", "kills", "deaths", "assists"):
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)

        return df[cls.GAMES_COLUMNS].sort_values("date", ascending=False).reset_index(drop=True)


load_data = OracleElixirProcessor.load_data
load_drafts = OracleElixirProcessor.load_drafts
compute_champion_roles = OracleElixirProcessor.compute_champion_roles
champion_pro_summary = OracleElixirProcessor.champion_pro_summary
load_multiple_csvs = OracleElixirProcessor.load_multiple_csvs
build_games_table = OracleElixirProcessor.build_games_table


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", nargs="+", required=True, help="Path(s) to Oracle's Elixir season CSV(s)")
    parser.add_argument("--out", default="pro_champion_stats.csv")
    parser.add_argument("--drafts-out", default="pro_drafts.csv")
    parser.add_argument("--games-out", default="pro_games.csv")
    args = parser.parse_args()

    player_rows, bans, drafts = OracleElixirProcessor.load_multiple_csvs(args.csv)
    print(f"Loaded {len(player_rows)} player rows, {len(bans)} bans, and {len(drafts)} drafts across {player_rows['gameid'].nunique()} games")

    summary = champion_pro_summary(player_rows, bans)
    summary.to_csv(args.out, index=False)
    print(f"Wrote pro stats to {args.out}")

    drafts.to_csv(args.drafts_out, index=False)
    print(f"Wrote {len(drafts)} draft rows to {args.drafts_out}")

    games = build_games_table(player_rows)
    games.to_csv(args.games_out, index=False)
    print(f"Wrote {len(games)} game rows to {args.games_out}")
