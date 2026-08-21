"""
Loads a pro_champion_stats CSV (output of oracle_elixir.py) into the
pro_champion_stats table in Postgres.

Usage:
    python -m ingestion.load_pro_stats --csv pro_champion_stats.csv

Rows are upserted on (champion, patch, league) so it's safe to re-run.
"""
import argparse
import os

import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()


def load(csv_path: str, database_url: str) -> None:
    df = pd.read_csv(csv_path)

    df["winrate"] = df["winrate"].clip(0, 0.9999).round(4)
    df["pick_rate"] = df["pick_rate"].clip(0, 0.9999).round(4)
    df["ban_rate"] = df["ban_rate"].clip(0, 0.9999).round(4)
    df["presence"] = df["presence"].clip(0, 0.9999).round(4)

    engine = create_engine(database_url)

    upsert_sql = text("""
        INSERT INTO pro_champion_stats
            (champion, patch, league, games_played, wins, bans, total_games,
             winrate, pick_rate, ban_rate, presence, kda, avg_dpm, avg_gd15, updated_at)
        VALUES
            (:champion, :patch, :league, :games_played, :wins, :bans, :total_games,
             :winrate, :pick_rate, :ban_rate, :presence, :kda, :avg_dpm, :avg_gd15, now())
        ON CONFLICT (champion, patch, league) DO UPDATE SET
            games_played = EXCLUDED.games_played,
            wins         = EXCLUDED.wins,
            bans         = EXCLUDED.bans,
            total_games  = EXCLUDED.total_games,
            winrate      = EXCLUDED.winrate,
            pick_rate    = EXCLUDED.pick_rate,
            ban_rate     = EXCLUDED.ban_rate,
            presence     = EXCLUDED.presence,
            kda          = EXCLUDED.kda,
            avg_dpm      = EXCLUDED.avg_dpm,
            avg_gd15     = EXCLUDED.avg_gd15,
            updated_at   = now()
    """)

    cols = ["champion", "patch", "league", "games_played", "wins", "bans", "total_games",
            "winrate", "pick_rate", "ban_rate", "presence", "kda", "avg_dpm", "avg_gd15"]
    rows = df[cols].to_dict(orient="records")

    with engine.begin() as conn:
        conn.execute(upsert_sql, rows)

    print(f"Upserted {len(rows)} rows into pro_champion_stats")

    df = pd.read_csv(csv_path)

    required = {"champion", "patch", "league", "games_played", "wins", "winrate", "pick_rate"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"CSV is missing expected columns: {missing}")

    # Clamp rates to [0, 1] to satisfy the NUMERIC(5,4) constraint
    df["winrate"] = df["winrate"].clip(0, 0.9999).round(4)
    df["pick_rate"] = df["pick_rate"].clip(0, 0.9999).round(4)

    engine = create_engine(database_url)

    # Upsert: insert or update on conflict
    upsert_sql = text("""
        INSERT INTO pro_champion_stats
            (champion, patch, league, games_played, wins, winrate, pick_rate, updated_at)
        VALUES
            (:champion, :patch, :league, :games_played, :wins, :winrate, :pick_rate, now())
        ON CONFLICT (champion, patch, league) DO UPDATE SET
            games_played = EXCLUDED.games_played,
            wins         = EXCLUDED.wins,
            winrate      = EXCLUDED.winrate,
            pick_rate    = EXCLUDED.pick_rate,
            updated_at   = now()
    """)

    rows = df[["champion", "patch", "league", "games_played", "wins", "winrate", "pick_rate"]].to_dict(orient="records")

    with engine.begin() as conn:
        conn.execute(upsert_sql, rows)

    print(f"Upserted {len(rows)} rows into pro_champion_stats")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True, help="Path to pro_champion_stats.csv")
    parser.add_argument(
        "--db",
        default=os.environ.get("DATABASE_URL"),
        help="Postgres connection string (defaults to DATABASE_URL env var)",
    )
    args = parser.parse_args()

    if not args.db:
        raise SystemExit("ERROR: set DATABASE_URL in .env or pass --db")

    load(args.csv, args.db)
