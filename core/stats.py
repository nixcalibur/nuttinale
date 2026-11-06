"""Pro-play statistics aggregation and meta calculations."""
import pandas as pd

from core.patches import canonical_patch, patch_sort_key

_SUM_COLS = ["games_played", "wins", "bans", "total_games"]
_MEAN_COLS = ["avg_dpm", "avg_gd15", "kda"]

ROLE_META_ORDER = (
    ("top", "TOP"),
    ("jng", "JG"),
    ("mid", "MID"),
    ("bot", "ADC"),
    ("sup", "SUP"),
)


class StatsAnalyzer:
    """Performs pro-play rate aggregations and role meta analysis."""

    @staticmethod
    def collapse_stats(d: pd.DataFrame) -> pd.DataFrame:
        """Collapses multi-league or multi-patch stats into weighted aggregates per champion."""
        if d.empty or "champion" not in d.columns or not d["champion"].duplicated().any():
            return d
        agg = {c: (c, "sum") for c in _SUM_COLS if c in d.columns}
        agg.update({c: (c, "mean") for c in _MEAN_COLS if c in d.columns})
        for rcol in ("presence", "pick_rate", "ban_rate", "winrate"):
            if rcol in d.columns and rcol not in agg:
                agg[rcol] = (rcol, "mean")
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
    ) -> list[dict]:
        """Generates top meta champions per role based on presence and winrate.

        Guarantees at least min_champs champions per role (TOP, JG, MID, ADC, SUP)
        using multi-tier backfill. Supports patch='All Patches' for full-season rankings.
        """
        if df.empty:
            return []

        df = df.copy()
        is_all = patch and str(patch).lower() in ("all", "all patches")
        if not is_all:
            df["patch"] = df["patch"].map(canonical_patch)
            patches = sorted(df["patch"].unique(), key=patch_sort_key, reverse=True)
            target_patch = canonical_patch(patch) if patch else (patches[0] if patches else None)
            patch_df = cls.collapse_stats(df[df["patch"] == target_patch]) if target_patch else pd.DataFrame()
        else:
            target_patch = None
            patch_df = cls.collapse_stats(df)
        overall_df = cls.collapse_stats(df)

        def _calc_meta_score(row: pd.Series) -> float:
            pres = float(row.get("presence", 0.0) or 0.0)
            wr = float(row.get("winrate", 0.5) or 0.5)
            games = float(row.get("games_played", 0.0) or 0.0)
            wins = float(row.get("wins", 0.0) or 0.0)
            # Bayesian shrinkage winrate: shrink toward 50% with k=5 prior
            if games > 0:
                eff_wr = (wins + 2.5) / (games + 5.0)
            else:
                eff_wr = wr
            return 0.65 * pres + 0.35 * eff_wr

        if not patch_df.empty:
            patch_df["meta_score"] = patch_df.apply(_calc_meta_score, axis=1)
        if not overall_df.empty:
            overall_df["meta_score"] = overall_df.apply(_calc_meta_score, axis=1)

        role_results = []
        for role_key, role_label in ROLE_META_ORDER:
            selected_champs = []
            seen = set()

            # Tier 1: Target patch champions with active presence
            if not patch_df.empty:
                role_pool = patch_df[
                    patch_df["champion"].map(lambda c: role_key in champ_roles.get(c, ()))
                ].sort_values(by=["meta_score", "presence", "winrate"], ascending=[False, False, False])

                for _, r in role_pool.iterrows():
                    c = r["champion"]
                    if c not in seen and (r.get("presence", 0) > 0 or r.get("games_played", 0) > 0):
                        seen.add(c)
                        selected_champs.append({
                            "champion": c,
                            "presence": float(r.get("presence", 0.0) or 0.0),
                            "winrate": float(r.get("winrate", 0.0) or 0.0),
                            "games": int(r.get("games_played", 0) or 0),
                            "score": float(r.get("meta_score", 0.0) or 0.0),
                        })
                        if len(selected_champs) >= min_champs:
                            break

            # Tier 2: Backfill from multi-patch overall data
            if len(selected_champs) < min_champs and not overall_df.empty:
                overall_pool = overall_df[
                    overall_df["champion"].map(lambda c: role_key in champ_roles.get(c, ()))
                ].sort_values(by=["meta_score", "presence", "winrate"], ascending=[False, False, False])

                for _, r in overall_pool.iterrows():
                    c = r["champion"]
                    if c not in seen:
                        seen.add(c)
                        selected_champs.append({
                            "champion": c,
                            "presence": float(r.get("presence", 0.0) or 0.0),
                            "winrate": float(r.get("winrate", 0.0) or 0.0),
                            "games": int(r.get("games_played", 0) or 0),
                            "score": float(r.get("meta_score", 0.0) or 0.0),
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
