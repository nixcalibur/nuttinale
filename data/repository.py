"""Repository pattern for loading tournament pro stats, drafts, patch notes, and champion roles."""
import os
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

from core.patches import canonical_patch, patch_season, patch_sort_key

load_dotenv()

MAJOR_LEAGUES = ["LCK", "LPL", "LEC", "LCS", "MSI", "WLDs", "FST", "EWC"]
ROOT_DIR = Path(__file__).resolve().parent.parent


class StatsRepository:
    """Manages database access with seamless CSV file fallback."""

    def __init__(self, db_url: str | None = None):
        self.db_url = db_url or os.environ.get("DATABASE_URL")
        self._engine = None
        self._engine_checked = False
        self._pro_stats_cache: pd.DataFrame | None = None
        self._drafts_cache: dict[str, pd.DataFrame] = {}
        self._patch_changes_cache: dict[str, pd.DataFrame] = {}
        self._roles_cache: dict[str, dict[str, tuple[str, ...]]] = {}

    def get_engine(self):
        """Returns SQLAlchemy engine if database is reachable, else None (probed at most once)."""
        if not self.db_url:
            return None
        if self._engine_checked:
            return self._engine
        self._engine_checked = True
        try:
            eng = create_engine(self.db_url)
            with eng.connect() as conn:
                conn.execute(text("SELECT 1"))
            self._engine = eng
            return self._engine
        except Exception:
            self._engine = None
            return None

    def load_pro_stats(self) -> pd.DataFrame:
        """Loads pro champion stats from Postgres table or pro_champion_stats.csv fallback."""
        if self._pro_stats_cache is not None:
            return self._pro_stats_cache

        engine = self.get_engine()
        if engine is not None:
            try:
                sql = text(
                    "SELECT champion, patch, league, games_played, wins, bans, total_games, "
                    "winrate, pick_rate, ban_rate, presence, kda, avg_dpm, avg_gd15 "
                    "FROM pro_champion_stats "
                    "ORDER BY games_played DESC"
                )
                with engine.connect() as conn:
                    df = pd.read_sql(sql, conn)
                if not df.empty:
                    df["patch"] = df["patch"].map(canonical_patch)
                    self._pro_stats_cache = df
                    return self._pro_stats_cache
            except Exception:
                pass

        csv_path = ROOT_DIR / "pro_champion_stats.csv"
        if csv_path.exists():
            df = pd.read_csv(csv_path)
            cols = [
                "champion", "patch", "league", "games_played", "wins", "bans", "total_games",
                "winrate", "pick_rate", "ban_rate", "presence", "kda", "avg_dpm", "avg_gd15",
            ]
            present_cols = [c for c in cols if c in df.columns]
            df = df[present_cols].copy()
            df["patch"] = df["patch"].map(canonical_patch)
            self._pro_stats_cache = df
            return self._pro_stats_cache

        empty = pd.DataFrame()
        self._pro_stats_cache = empty
        return empty

    def get_season_patches(self, pro_df: pd.DataFrame | None = None, season_int: int | None = None) -> list[str]:
        """Returns sorted canonical patch versions for a season from pro matches and patch notes."""
        patches = set()
        if pro_df is not None and not pro_df.empty and "patch" in pro_df.columns:
            if season_int is not None:
                p_subset = pro_df[pro_df["patch"].map(patch_season) == season_int]["patch"]
            else:
                p_subset = pro_df["patch"]
            patches.update(p_subset.dropna().map(canonical_patch).unique())

        changes_df = self.load_patch_changes()
        if changes_df is not None and not changes_df.empty and "patch" in changes_df.columns:
            if season_int is not None:
                c_subset = changes_df[changes_df["patch"].map(patch_season) == season_int]["patch"]
            else:
                c_subset = changes_df["patch"]
            patches.update(c_subset.dropna().map(canonical_patch).unique())

        return sorted(patches, key=patch_sort_key, reverse=True)

    def load_drafts(self, filename: str = "pro_drafts.csv") -> pd.DataFrame:
        """Loads tournament drafts from pro_drafts.csv."""
        if filename in self._drafts_cache:
            return self._drafts_cache[filename]

        csv_path = ROOT_DIR / filename
        if not csv_path.exists():
            empty = pd.DataFrame()
            self._drafts_cache[filename] = empty
            return empty

        df = pd.read_csv(csv_path)
        df["patch"] = df["patch"].map(canonical_patch)
        self._drafts_cache[filename] = df
        return df

    def load_patch_changes(self, filename: str = "patch_changes.csv") -> pd.DataFrame:
        """Loads patch balance changes from DB or patch_changes.csv fallback."""
        if filename in self._patch_changes_cache:
            return self._patch_changes_cache[filename]

        engine = self.get_engine()
        if engine is not None:
            try:
                with engine.connect() as conn:
                    df = pd.read_sql(
                        "SELECT patch, champion, category, detail FROM patch_champion_changes ORDER BY patch DESC",
                        conn,
                    )
                    if not df.empty:
                        df["patch"] = df["patch"].map(canonical_patch)
                        self._patch_changes_cache[filename] = df
                        return df
            except Exception:
                pass

        csv_path = ROOT_DIR / filename
        if csv_path.exists():
            df = pd.read_csv(csv_path)
            if "line_clean" in df.columns and "detail" not in df.columns:
                df = df.rename(columns={"line_clean": "detail"})
            cols = [c for c in ("patch", "champion", "category", "detail") if c in df.columns]
            df = df[cols].copy()
            df["patch"] = df["patch"].map(canonical_patch)
            self._patch_changes_cache[filename] = df
            return df

        empty = pd.DataFrame()
        self._patch_changes_cache[filename] = empty
        return empty

    def load_champion_roles(self, filename: str = "pro_champion_stats.csv") -> dict[str, tuple[str, ...]]:
        """Loads champion viable pro roles mapping from pro_champion_stats.csv."""
        if filename in self._roles_cache:
            return self._roles_cache[filename]

        csv_path = ROOT_DIR / filename
        if not csv_path.exists():
            self._roles_cache[filename] = {}
            return {}
        try:
            df = pd.read_csv(csv_path, usecols=["champion", "roles"]).dropna().drop_duplicates(subset=["champion"])
            out = {}
            for _, r in df.iterrows():
                parts = tuple(p.strip().lower() for p in str(r["roles"]).split(",") if p.strip())
                if parts:
                    out[str(r["champion"])] = parts
            self._roles_cache[filename] = out
            return out
        except Exception:
            self._roles_cache[filename] = {}
            return {}
