"""Pro-play statistics aggregation and meta calculations."""
import pandas as pd

from core.patches import (
    canonical_patch,
    patch_sort_key,
    is_all_patches,
    safe_canonical_patch,
)

_SUM_COLS = ["games_played", "wins", "bans", "total_games"]
_MEAN_COLS = ["avg_dpm", "avg_gd15", "kda"]

ROLE_META_ORDER = (
    ("top", "TOP"),
    ("jng", "JG"),
    ("mid", "MID"),
    ("bot", "ADC"),
    ("sup", "SUP"),
)


def _safe_float(val, default: float = 0.0) -> float:
    """Safely converts val to float; returns default if val is None, NaN, or non-numeric."""
    if val is None or pd.isna(val):
        return default
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


def _safe_int(val, default: int = 0) -> int:
    """Safely converts val to int; returns default if val is None, NaN, or non-numeric."""
    if val is None or pd.isna(val):
        return default
    try:
        return int(val)
    except (ValueError, TypeError):
        return default


def _calc_meta_score(row: pd.Series) -> float:
    """Computes composite meta score for a champion row with Bayesian shrinkage."""
    pres = _safe_float(row.get("presence", 0.0))
    wr = _safe_float(row.get("winrate", 0.5), default=0.5)
    games = _safe_float(row.get("games_played", 0.0))
    wins = _safe_float(row.get("wins", 0.0))
    # Bayesian shrinkage winrate: shrink toward 50% with k=5 prior
    if games > 0:
        eff_wr = (wins + 2.5) / (games + 5.0)
    else:
        eff_wr = wr
    return 0.65 * pres + 0.35 * eff_wr


def _calc_meta_score_series(d: pd.DataFrame) -> pd.Series:
    """Vectorized calculation of meta_score for a DataFrame."""
    if d.empty:
        return pd.Series(dtype=float)
    pres = d["presence"].fillna(0.0).astype(float) if "presence" in d.columns else pd.Series(0.0, index=d.index)
    wr = d["winrate"].fillna(0.5).astype(float) if "winrate" in d.columns else pd.Series(0.5, index=d.index)
    games = d["games_played"].fillna(0.0).astype(float) if "games_played" in d.columns else pd.Series(0.0, index=d.index)
    wins = d["wins"].fillna(0.0).astype(float) if "wins" in d.columns else pd.Series(0.0, index=d.index)
    eff_wr = ((wins + 2.5) / (games + 5.0)).where(games > 0, wr)
    return 0.65 * pres + 0.35 * eff_wr


class StatsAnalyzer:
    """Performs pro-play rate aggregations and role meta analysis."""

    @staticmethod
    def collapse_stats(d: pd.DataFrame) -> pd.DataFrame:
        """Collapses multi-league or multi-patch stats into weighted aggregates per champion."""
        if d.empty or "champion" not in d.columns or not d["champion"].duplicated().any():
            return d.copy()

        has_games = "games_played" in d.columns
        mean_cols = [c for c in _MEAN_COLS if c in d.columns]

        agg = {c: (c, "sum") for c in _SUM_COLS if c in d.columns}
        if not (has_games and mean_cols):
            agg.update({c: (c, "mean") for c in mean_cols})
        for rcol in ("presence", "pick_rate", "ban_rate", "winrate"):
            if rcol in d.columns and rcol not in agg:
                agg[rcol] = (rcol, "mean")

        if has_games and mean_cols:
            d_work = d.copy()
            gp_weight = d_work["games_played"].clip(lower=0)
            weighted_col_names = {}
            for col in mean_cols:
                wcol_name = f"_weighted_{col}"
                unwcol_name = f"_unweighted_{col}"
                weighted_col_names[col] = (wcol_name, unwcol_name)
                d_work[wcol_name] = d_work[col] * gp_weight
                agg[wcol_name] = (wcol_name, "sum")
                agg[unwcol_name] = (col, "mean")
            out = d_work.groupby("champion", as_index=False).agg(**agg)
            tot_gp = out["games_played"].clip(lower=0)
            gp_denom = tot_gp.clip(lower=1)
            for col in mean_cols:
                wcol_name, unwcol_name = weighted_col_names[col]
                out[col] = (out[wcol_name] / gp_denom).where(tot_gp > 0, out[unwcol_name])
                out.drop(columns=[wcol_name, unwcol_name], inplace=True)
        else:
            out = d.groupby("champion", as_index=False).agg(**agg)

        if {"games_played", "bans", "total_games"} <= set(out.columns):
            denom = out["total_games"].clip(lower=1)
            out["presence"] = (out["games_played"] + out["bans"]) / denom
            out["pick_rate"] = out["games_played"] / denom
            out["ban_rate"] = out["bans"] / denom
        if {"wins", "games_played"} <= set(out.columns):
            out["winrate"] = out["wins"] / out["games_played"].clip(lower=1)
        return out

    @staticmethod
    def rates_by_patch(df: pd.DataFrame) -> pd.DataFrame:
        """Aggregates winrate and pick rate by patch and champion."""
        g = (
            df.groupby(["patch", "champion"], as_index=False)
            .agg(games_played=("games_played", "sum"), wins=("wins", "sum"), total_games=("total_games", "sum"))
        )
        g["winrate"] = g["wins"] / g["games_played"].clip(lower=1)
        g["pick_rate"] = g["games_played"] / g["total_games"].clip(lower=1)
        return g.sort_values("patch", key=lambda s: s.map(patch_sort_key))

    @classmethod
    def generate_role_meta(
        cls,
        df: pd.DataFrame,
        champ_roles: dict[str, tuple[str, ...]],
        patch: str | None = None,
        min_champs: int = 5,
        include_all: bool = False,
    ) -> list[dict]:
        """Generates top meta champions per role based on presence and winrate.

        Guarantees at least min_champs champions per role (TOP, JG, MID, ADC, SUP).
        When include_all=True, returns all champions assigned to the role, with unplayed
        champions set to 0% presence and 0W-0L. Supports patch='All Patches'.
        """
        if df.empty and not (include_all and champ_roles):
            return []

        df = df.copy()
        is_all = is_all_patches(patch)
        if not is_all:
            if not df.empty and "patch" in df.columns:
                df["patch"] = df["patch"].map(canonical_patch)
                patches = sorted(df["patch"].unique(), key=patch_sort_key, reverse=True)
            else:
                patches = []
            target_patch = safe_canonical_patch(patch) if patch else (patches[0] if patches else None)
            patch_df = cls.collapse_stats(df[df["patch"] == target_patch]) if (target_patch and not df.empty and "patch" in df.columns) else pd.DataFrame()
            overall_df = cls.collapse_stats(df)
        else:
            target_patch = None
            patch_df = cls.collapse_stats(df)
            overall_df = patch_df

        if not patch_df.empty:
            patch_df["meta_score"] = _calc_meta_score_series(patch_df)
        if not overall_df.empty and overall_df is not patch_df:
            overall_df["meta_score"] = _calc_meta_score_series(overall_df)

        overall_scores = (
            dict(zip(overall_df["champion"], overall_df["meta_score"]))
            if not overall_df.empty and "champion" in overall_df.columns and "meta_score" in overall_df.columns
            else {}
        )

        role_results = []
        for role_key, role_label in ROLE_META_ORDER:
            selected_champs = []
            seen = set()

            # Tier 1: Target patch/filter champions with active presence or games
            if not patch_df.empty:
                role_pool = patch_df[
                    patch_df["champion"].map(lambda c: role_key in champ_roles.get(c, ()))
                ].sort_values(by=["meta_score", "presence", "winrate", "games_played"], ascending=[False, False, False, False])

                for _, r in role_pool.iterrows():
                    c = r["champion"]
                    pres_val = _safe_float(r.get("presence", 0.0))
                    gp_val = _safe_int(r.get("games_played", 0))
                    if c not in seen and (pres_val > 0 or gp_val > 0):
                        seen.add(c)
                        games = gp_val
                        wins = _safe_int(r.get("wins", 0))
                        losses = max(0, games - wins)
                        selected_champs.append({
                            "champion": c,
                            "presence": pres_val,
                            "winrate": _safe_float(r.get("winrate", 0.0)),
                            "games": games,
                            "wins": wins,
                            "losses": losses,
                            "score": _safe_float(r.get("meta_score", 0.0)),
                        })
                        if not include_all and len(selected_champs) >= min_champs:
                            break

            # If include_all: append all remaining champions assigned to this role in champ_roles
            if include_all:
                remaining = []
                for c, r_tuple in champ_roles.items():
                    if role_key in r_tuple and c not in seen:
                        seen.add(c)
                        overall_score = _safe_float(overall_scores.get(c, 0.0))
                        remaining.append((overall_score, c))
                # Sort remaining by overall_score descending, then champion name ascending
                remaining.sort(key=lambda x: (-x[0], x[1]))
                for _, c in remaining:
                    selected_champs.append({
                        "champion": c,
                        "presence": 0.0,
                        "winrate": 0.0,
                        "games": 0,
                        "wins": 0,
                        "losses": 0,
                        "score": 0.0,
                    })
            else:
                # Tier 2: Backfill from multi-patch overall data
                if len(selected_champs) < min_champs and not overall_df.empty:
                    overall_pool = overall_df[
                        overall_df["champion"].map(lambda c: role_key in champ_roles.get(c, ()))
                    ].sort_values(by=["meta_score", "presence", "winrate"], ascending=[False, False, False])

                    for _, r in overall_pool.iterrows():
                        c = r["champion"]
                        if c not in seen:
                            seen.add(c)
                            games = _safe_int(r.get("games_played", 0))
                            wins = _safe_int(r.get("wins", 0))
                            losses = max(0, games - wins)
                            selected_champs.append({
                                "champion": c,
                                "presence": _safe_float(r.get("presence", 0.0)),
                                "winrate": _safe_float(r.get("winrate", 0.0)),
                                "games": games,
                                "wins": wins,
                                "losses": losses,
                                "score": _safe_float(r.get("meta_score", 0.0)),
                            })
                            if len(selected_champs) >= min_champs:
                                break

                # Tier 3: Static pool fallback
                if len(selected_champs) < min_champs:
                    for c, r_tuple in sorted(champ_roles.items()):
                        if role_key in r_tuple and c not in seen:
                            seen.add(c)
                            selected_champs.append({
                                "champion": c,
                                "presence": 0.0,
                                "winrate": 0.0,
                                "games": 0,
                                "wins": 0,
                                "losses": 0,
                                "score": 0.0,
                            })
                            if len(selected_champs) >= min_champs:
                                break

            role_results.append({
                "role_key": role_key,
                "label": role_label,
                "champions": selected_champs,
            })

        return role_results


# Module-level convenience functions
collapse_stats = StatsAnalyzer.collapse_stats
rates_by_patch = StatsAnalyzer.rates_by_patch
generate_role_meta = StatsAnalyzer.generate_role_meta
