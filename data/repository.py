"""Repository pattern for loading tournament pro stats, drafts, patch notes, and champion roles."""
import os
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
import streamlit as st

from core.patches import canonical_patch

load_dotenv()

MAJOR_LEAGUES = ["LCK", "LPL", "LEC", "LCS"]
ROOT_DIR = Path(__file__).resolve().parent.parent


class StatsRepository:
    """Manages database access with seamless CSV file fallback."""

    def __init__(self, db_url: str | None = None):
        self.db_url = db_url or os.environ.get("DATABASE_URL")
        self._engine = None
        self._engine_checked = False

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

    @st.cache_data(ttl=300, show_spinner=False)
    def load_pro_stats(_self) -> pd.DataFrame:
        """Loads pro champion stats from Postgres table or pro_champion_stats.csv fallback."""
        engine = _self.get_engine()
        if engine is not None:
            try:
                sql = text(
                    "SELECT champion, patch, league, games_played, wins, bans, total_games, "
                    "winrate, pick_rate, ban_rate, presence, kda, avg_dpm, avg_gd15 "
                    "FROM pro_champion_stats "
                    "WHERE league IN ('LCK', 'LPL', 'LEC', 'LCS') "
                    "ORDER BY games_played DESC"
                )
                with engine.connect() as conn:
                    df = pd.read_sql(sql, conn)
                if not df.empty:
                    df["patch"] = df["patch"].map(canonical_patch)
                    return df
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
            if "league" in df.columns:
                df = df[df["league"].isin(MAJOR_LEAGUES)]
            df["patch"] = df["patch"].map(canonical_patch)
            return df

        return pd.DataFrame()

    @st.cache_data(ttl=300, show_spinner=False)
    def load_drafts(_self, filename: str = "pro_drafts.csv") -> pd.DataFrame:
        """Loads tournament drafts from pro_drafts.csv."""
        csv_path = ROOT_DIR / filename
        if not csv_path.exists():
            return pd.DataFrame()
        df = pd.read_csv(csv_path)
        df["patch"] = df["patch"].map(canonical_patch)
        return df

    @st.cache_data(ttl=300, show_spinner=False)
    def load_patch_changes(_self, filename: str = "patch_changes.csv") -> pd.DataFrame:
        """Loads patch balance changes from DB or patch_changes.csv fallback."""
        engine = _self.get_engine()
        if engine is not None:
            try:
                with engine.connect() as conn:
                    df = pd.read_sql(
                        "SELECT patch, champion, category, detail FROM patch_champion_changes ORDER BY patch DESC",
                        conn,
                    )
                    if not df.empty:
                        df["patch"] = df["patch"].map(canonical_patch)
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
            return df

        return pd.DataFrame()

    @st.cache_data(ttl=300, show_spinner=False)
    def load_champion_roles(_self, filename: str = "pro_champion_stats.csv") -> dict[str, tuple[str, ...]]:
        """Loads champion viable pro roles mapping from pro_champion_stats.csv."""
        csv_path = ROOT_DIR / filename
        if not csv_path.exists():
            return {}
        try:
            df = pd.read_csv(csv_path, usecols=["champion", "roles"]).dropna().drop_duplicates(subset=["champion"])
            out = {}
            for _, r in df.iterrows():
                parts = tuple(p.strip().lower() for p in str(r["roles"]).split(",") if p.strip())
                if parts:
                    out[str(r["champion"])] = parts
            return out
        except Exception:
            return {}
