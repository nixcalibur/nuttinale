"""
Loads the output of oracle_elixir.py (per-champion, per-patch, per-league
pro stats) into the pro_champion_stats table. Safe to re-run -- upserts on
the (champion, patch, league) primary key so re-loading an updated CSV just
refreshes the numbers instead of duplicating rows.

    python -m ingestion.load_pro_stats --csv pro_champion_stats.csv
"""
import argparse

import pandas as pd
from sqlalchemy import text

from db.session import get_engine

UPSERT_SQL = text("""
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


def load(csv_path: str):
    df = pd.read_csv(csv_path)
    if "league" not in df.columns:
        df["league"] = "ALL"

    engine = get_engine()
    rows = df[["champion", "patch", "league", "games_played", "wins", "winrate", "pick_rate"]]
    rows = rows.to_dict(orient="records")

    with engine.begin() as conn:
        for row in rows:
            conn.execute(UPSERT_SQL, row)

    print(f"Upserted {len(rows)} rows into pro_champion_stats")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True, help="Output of oracle_elixir.py")
    args = parser.parse_args()
    load(args.csv)
