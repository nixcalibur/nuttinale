"""
Loads a patch_changes CSV (output of ingestion.patch_notes) into the
patch_champion_changes table in Postgres.

    python -m ingestion.load_patch_changes --csv patch_changes.csv
"""
import argparse
import os

import pandas as pd
from sqlalchemy import create_engine, text

from dotenv import load_dotenv

from core.patches import canonical_patch

load_dotenv()

CREATE_SQL = """
CREATE TABLE IF NOT EXISTS patch_champion_changes (
    patch     TEXT NOT NULL,
    champion  TEXT NOT NULL,
    category  TEXT NOT NULL,   -- buff / nerf / bugfix / change
    detail    TEXT NOT NULL,   -- cleaned human-readable change line
    PRIMARY KEY (patch, champion, detail)
);
CREATE INDEX IF NOT EXISTS idx_pcc_champion ON patch_champion_changes(champion);
"""


def load(csv_path: str):
    df = pd.read_csv(csv_path, dtype={"patch": str})
    df = df.rename(columns={"line_clean": "detail"})[["patch", "champion", "category", "detail"]]
    df["patch"] = df["patch"].map(canonical_patch)
    df = df.dropna(subset=["detail"])
    df = df[df["detail"].astype(str).str.strip().ne("")]
    df = df.drop_duplicates()

    engine = create_engine(os.environ["DATABASE_URL"])
    with engine.begin() as conn:
        conn.execute(text(CREATE_SQL))
        # idempotent: wipe-and-load per patch included in the CSV
        patches = df["patch"].unique().tolist()
        for p in patches:
            conn.execute(text("DELETE FROM patch_champion_changes WHERE patch = :p"), {"p": p})
        df.to_sql("patch_champion_changes", conn, if_exists="append", index=False,
                  method="multi", chunksize=500)
    return len(df), len(patches)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--csv", default="patch_changes.csv")
    args = ap.parse_args()

    n_rows, n_patches = load(args.csv)
    print(f"Loaded {n_rows} change rows across {n_patches} patches into patch_champion_changes")
