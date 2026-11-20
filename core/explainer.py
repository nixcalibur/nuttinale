"""Why-this-champ explanations combining stats, drafts, and patch notes."""
import pandas as pd

from core.patches import canonical_patch, patch_sort_key
from core.stats import collapse_stats
from core.draft_engine import first_pick_rates
from core.usability import heuristic_usable

_MAX_NOTE_BULLETS = 3
_FIRST_PICK_MIN = 0.05  # omit below 5% of first picks


class ChampionExplainer:
    """Generates human-readable competitive rationale for champion priority and drafts."""

    @classmethod
    def explain_priority(
        cls,
        champ: str,
        patch: str,
        league: str | None,
        stats_df: pd.DataFrame,
        drafts_df: pd.DataFrame | None,
        changes_df: pd.DataFrame | None,
    ) -> list[str]:
        is_all_patches = patch and str(patch).lower() in ("all", "all patches")
        if not is_all_patches:
            patch = canonical_patch(patch)
        if stats_df is None or stats_df.empty:
            return []
        df = stats_df[stats_df["champion"] == champ]
        if df.empty:
            return []
        if "patch" in df.columns and not is_all_patches:
            df = df[df["patch"].map(canonical_patch) == patch]
        if league and "league" in df.columns:
            df = df[df["league"] == league]
        else:
            df = collapse_stats(df)
        if df.empty:
            return []

        presence = float(df["presence"].iloc[0] if "presence" in df.columns else df["presence"].mean())
        if is_all_patches:
            bullets = [f"{presence:.0%} overall season presence"]
        else:
            bullets = [f"{presence:.0%} presence on patch {patch}"]

        if "pick_rate" in df.columns and "ban_rate" in df.columns:
            pick = float(df["pick_rate"].iloc[0])
            ban = float(df["ban_rate"].iloc[0])
            bullets.append(f"{pick:.0%} pick / {ban:.0%} ban")

        if not is_all_patches:
            delta = cls._presence_delta(champ, patch, league, stats_df, presence)
            if delta:
                bullets.append(delta)

        fp = cls._first_pick_bullet(champ, patch, league, drafts_df)
        if fp:
            bullets.append(fp)

        bullets.extend(cls._patch_note_bullets(champ, patch, changes_df))
        return bullets

    @classmethod
    def draft_recommendation_reasons(
        cls,
        champ: str,
        patch: str,
        league: str | None,
        stats_df: pd.DataFrame,
        drafts_df: pd.DataFrame | None,
        changes_df: pd.DataFrame | None,
        champ_roles: dict[str, tuple[str, ...]] | None = None,
    ) -> list[str]:
        """Generates 2-3 clear, scannable strength/context bullets for draft cards."""
        is_all_patches = patch and str(patch).lower() in ("all", "all patches")
        if not is_all_patches:
            patch = canonical_patch(patch)
        if stats_df is None or stats_df.empty:
            return []
        df = stats_df[stats_df["champion"] == champ]
        if df.empty:
            return []
        if "patch" in df.columns and not is_all_patches:
            df = df[df["patch"].map(canonical_patch) == patch]
        if league and "league" in df.columns:
            df = df[df["league"] == league]
        else:
            df = collapse_stats(df)
        if df.empty:
            return []

        row = df.iloc[0]
        bullets = []

        # 1. Multi-role Flex Signal
        roles = champ_roles.get(champ, ()) if champ_roles else ()
        if len(roles) > 1:
            role_str = " / ".join(r.upper() for r in roles)
            bullets.append(f"Flex threat ({role_str})")

        # 2. First-Pick / Ban Threat / In-Game Strength Signal
        fp = cls._first_pick_bullet(champ, patch, league, drafts_df)
        ban_rate = float(row["ban_rate"]) if "ban_rate" in row and not pd.isna(row["ban_rate"]) else 0.0
        avg_gd15 = float(row["avg_gd15"]) if "avg_gd15" in row and not pd.isna(row["avg_gd15"]) else 0.0
        avg_dpm = float(row["avg_dpm"]) if "avg_dpm" in row and not pd.isna(row["avg_dpm"]) else 0.0
        kda = float(row["kda"]) if "kda" in row and not pd.isna(row["kda"]) else 0.0
        pick_rate = float(row["pick_rate"]) if "pick_rate" in row and not pd.isna(row["pick_rate"]) else 0.0

        if fp:
            bullets.append(fp)
        elif ban_rate >= 0.35:
            bullets.append(f"High ban target ({ban_rate:.0%} ban rate)")
        elif avg_gd15 >= 200:
            bullets.append(f"Lane bully (+{avg_gd15:.0f} GD@15)")
        elif avg_dpm >= 650:
            bullets.append(f"High carry output ({avg_dpm:.0f} DPM)")
        elif kda >= 4.0:
            bullets.append(f"Reliable teamfighter ({kda:.1f} KDA)")
        elif pick_rate >= 0.20:
            bullets.append(f"Meta staple ({pick_rate:.0%} pick rate)")

        # 3. Recent Patch Balance Change Tag (short & clear)
        patch_bullets = cls._patch_note_bullets(champ, patch, changes_df)
        if patch_bullets:
            bullets.append(patch_bullets[0])

        return bullets[:2]

    @classmethod
    def explain_meta_champion(
        cls,
        champ: str,
        patch: str,
        league: str | None,
        stats_df: pd.DataFrame,
        drafts_df: pd.DataFrame | None,
        changes_df: pd.DataFrame | None,
        champ_roles: dict[str, tuple[str, ...]] | None = None,
    ) -> list[str]:
        """Synthesizes deduplicated priority and in-game performance explanations for the Role Meta drawer."""
        is_all_patches = patch and str(patch).lower() in ("all", "all patches")
        if is_all_patches:
            stats_collapsed = collapse_stats(stats_df) if not stats_df.empty else stats_df
            drafts_filtered = drafts_df
        else:
            p_can = canonical_patch(patch)
            stats_collapsed = collapse_stats(stats_df[stats_df["patch"].map(canonical_patch) == p_can]) if not stats_df.empty else stats_df
            drafts_filtered = drafts_df[drafts_df["patch"].map(canonical_patch) == p_can] if (drafts_df is not None and not drafts_df.empty) else drafts_df
        
        bullets_prio = cls.explain_priority(champ, patch, league, stats_df, drafts_df, changes_df)
        bullets_rec = cls.draft_recommendation_reasons(champ, patch, league, stats_collapsed, drafts_filtered, changes_df, champ_roles)

        combined = []
        seen = set()
        for b in bullets_prio + bullets_rec:
            key = b.strip().lower()
            if key not in seen:
                seen.add(key)
                combined.append(b)
        return combined

    @classmethod
    def _presence_delta(cls, champ: str, patch: str, league: str | None, stats: pd.DataFrame, presence: float) -> str | None:
        if str(patch).lower() in ("all", "all patches"):
            return None
        patches = sorted(stats["patch"].unique(), key=patch_sort_key)
        if patch not in patches:
            return None
        i = patches.index(patch)
        if i == 0:
            return None
        prev = patches[i - 1]
        prev_df = stats[(stats["champion"] == champ) & (stats["patch"] == prev)]
        if league:
            prev_df = prev_df[prev_df["league"] == league]
        else:
            prev_df = collapse_stats(prev_df)
        if prev_df.empty:
            return None
        prev_p = float(prev_df["presence"].iloc[0] if "presence" in prev_df.columns else prev_df["presence"].mean())
        pp = round((presence - prev_p) * 100)
        if pp == 0:
            return None
        sign = "+" if pp > 0 else ""
        return f"presence {sign}{pp}pp vs {prev}"

    @classmethod
    def _first_pick_bullet(cls, champ: str, patch: str, league: str | None, drafts_df: pd.DataFrame | None) -> str | None:
        if drafts_df is None or getattr(drafts_df, "empty", True):
            return None
        if "pick1" not in drafts_df.columns or "firstPick" not in drafts_df.columns:
            return None
        is_all_patches = patch and str(patch).lower() in ("all", "all patches")
        d = drafts_df
        if "patch" in d.columns and not is_all_patches:
            d = d[d["patch"].map(canonical_patch) == canonical_patch(patch)]
        if league and "league" in d.columns:
            d = d[d["league"] == league]
        rates = first_pick_rates(d)
        if champ not in rates.index:
            return None
        rate = float(rates[champ])
        if rate < _FIRST_PICK_MIN:
            return None
        suffix = "overall this season" if is_all_patches else "this patch"
        return f"{rate:.0%} of first-picks {suffix}"

    @classmethod
    def select_patch_notes(
        cls,
        champ: str,
        patch: str | None,
        changes_df: pd.DataFrame | None,
        limit: int = 4,
    ) -> list[dict[str, str]]:
        if changes_df is None or getattr(changes_df, "empty", True):
            return []
        c = changes_df.copy()
        if "line_clean" in c.columns and "detail" not in c.columns:
            c = c.rename(columns={"line_clean": "detail"})
        if "patch" not in c.columns or "detail" not in c.columns or "champion" not in c.columns:
            return []
        c = c[c["champion"] == champ]
        if c.empty:
            return []
        try:
            c["patch"] = c["patch"].map(canonical_patch)
        except (ValueError, TypeError):
            def _safe_canon(p):
                try:
                    return canonical_patch(p)
                except (ValueError, TypeError):
                    return None
            c["patch"] = c["patch"].map(_safe_canon)
            c = c[c["patch"].notna()]
            if c.empty:
                return []
        is_all_patches = not patch or str(patch).lower() in ("all", "all patches")
        if not is_all_patches:
            try:
                target_key = patch_sort_key(canonical_patch(patch))
            except (ValueError, TypeError):
                return []
            c = c[c["patch"].map(patch_sort_key) <= target_key]
        if c.empty:
            return []
        latest = max(c["patch"].unique(), key=patch_sort_key)
        rows = c[c["patch"] == latest]
        mask = pd.Series([heuristic_usable(d) for d in rows["detail"]], index=rows.index)
        rows = rows[mask]
        if rows.empty:
            return []
        if "category" in rows.columns:
            prefer = rows[rows["category"].isin(["buff", "nerf", "bugfix"])]
            use = prefer if not prefer.empty else rows
        else:
            use = rows
        use = use.drop_duplicates(subset=["detail"])
        out = []
        for r in use.head(limit).itertuples():
            cat = "" if pd.isna(getattr(r, "category", None)) else str(getattr(r, "category", ""))
            patch_val = "" if pd.isna(getattr(r, "patch", None)) else str(getattr(r, "patch", ""))
            detail_val = "" if pd.isna(getattr(r, "detail", None)) else str(getattr(r, "detail", ""))
            out.append({
                "patch": patch_val,
                "category": cat,
                "detail": detail_val,
            })
        return out

    @classmethod
    def _patch_note_bullets(cls, champ: str, patch: str, changes_df: pd.DataFrame | None) -> list[str]:
        notes = cls.select_patch_notes(champ, patch, changes_df, limit=_MAX_NOTE_BULLETS)
        out = []
        for n in notes:
            cat = n["category"].capitalize() if n["category"] else "Change"
            out.append(f"{cat} on {n['patch']}: {n['detail']}")
        return out


# Convenience functions for tests and backwards compatibility
explain_priority = ChampionExplainer.explain_priority
draft_recommendation_reasons = ChampionExplainer.draft_recommendation_reasons
explain_meta_champion = ChampionExplainer.explain_meta_champion
select_patch_notes = ChampionExplainer.select_patch_notes
