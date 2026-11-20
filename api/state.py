"""In-memory Application State and Services for the FastAPI backend."""
import logging
import math
from functools import lru_cache
from typing import Any
import pandas as pd

from core.patches import (
    canonical_patch,
    patch_season,
    patch_sort_key,
    available_seasons,
)
from core.stats import StatsAnalyzer, ROLE_META_ORDER
from core.explainer import ChampionExplainer
from core.draft_engine import (
    DraftEngine,
    ALL_ROLES,
    ROLE_DISPLAY_ORDER,
)
from core.matchup_engine import MatchupEngine
from core.ml_engine import MLEngine, UI_TO_ROLE
from data.repository import StatsRepository, MAJOR_LEAGUES
from data.ddragon import DataDragonClient
from api.schemas import (
    FilterOptionsResponse,
    SeasonOption,
    ChampionRosterItem,
    RoleMetaResponse,
    RoleMetaColumn,
    RoleMetaItem,
    ChampionDetailResponse,
    PatchNoteItem,
    LaneCounterItem,
    RecentGameItem,
    TeammateSynergyItem,
    DraftEvaluateRequest,
    DraftEvaluateResponse,
    DraftRecommendationItem,
    AssignedRoleItem,
    ChampionScoutResponse,
    RatingAxisItem,
    PatchTrendItem,
    LeaderboardResponse,
    LeaderboardRow,
    DraftPresetSummary,
    DraftPresetItem,
    DraftPresetsResponse,
    TeamListResponse,
    TeamBanStatItem,
    PlayerChampionPoolItem,
    PlayerScoutItem,
    TeamScoutResponse,
)


def _is_all_patches(patch: str | None) -> bool:
    """Returns True if patch filter represents all patches (empty, 'All', or 'All Patches')."""
    return not patch or str(patch).strip().lower() in ("all", "all patches")


def _safe_canonical_patch(patch: str | float | int | None) -> str | None:
    """Returns canonical 'MM.mm' patch string or None if patch is empty/all/malformed."""
    if _is_all_patches(str(patch) if patch is not None else None):
        return None
    try:
        return canonical_patch(patch)
    except (ValueError, TypeError):
        return None


def _safe_float(val: Any, default: float = 0.0) -> float:
    """Safely converts val to float, returning default if None, NaN, or non-finite."""
    if val is None or pd.isna(val):
        return default
    try:
        f = float(val)
        return default if math.isnan(f) or math.isinf(f) else f
    except (ValueError, TypeError):
        return default


def _safe_int(val: Any, default: int = 0) -> int:
    """Safely converts val to int, returning default if None, NaN, or invalid."""
    if val is None or pd.isna(val):
        return default
    try:
        f = float(val)
        return default if math.isnan(f) or math.isinf(f) else int(f)
    except (ValueError, TypeError):
        return default


class AppState:
    """Singleton holding in-memory datasets and analytical services."""

    def __init__(self):
        self.repo = StatsRepository()
        self.ddragon = DataDragonClient()
        self.pro_all: pd.DataFrame = pd.DataFrame()
        self.drafts: pd.DataFrame = pd.DataFrame()
        self.games: pd.DataFrame = pd.DataFrame()
        self.changes: pd.DataFrame = pd.DataFrame()
        self.roles: dict[str, tuple[str, ...]] = {}
        self.brackets: dict[str, str] = {}
        self.seasons: list[tuple[int, str]] = []
        self.patches_by_season: dict[int, list[str]] = {}
        self.all_champions: list[str] = []
        self._meta_cache: dict[tuple[int, str, str], RoleMetaResponse] = {}
        self._preset_index_cache: dict[int, tuple[list[str], list[DraftPresetSummary], dict[str, tuple[str, int, tuple[str, ...]]]]] = {}

    def initialize(self) -> None:
        """Loads and pre-aggregates all datasets into memory on server boot."""
        self.repo.refresh_derived_csvs_if_stale()
        self.pro_all = self.repo.load_pro_stats()
        self.drafts = self.repo.load_drafts()
        self.games = self.repo.load_games()
        self.changes = self.repo.load_patch_changes()
        self.roles = self.repo.load_champion_roles()
        self.brackets = self.repo.load_match_brackets()
        MLEngine.load_artifact()

        if not self.pro_all.empty:
            if "patch" in self.pro_all.columns:
                self.pro_all["_season"] = self.pro_all["patch"].map(patch_season)
                self.pro_all["_canon_patch"] = self.pro_all["patch"].map(lambda p: _safe_canonical_patch(p) or str(p))
            self.seasons = available_seasons(self.pro_all["patch"].dropna().unique())
            self.all_champions = sorted(self.pro_all["champion"].dropna().unique().tolist())
            for s_int, _ in self.seasons:
                s_patches = self.repo.get_season_patches(self.pro_all, s_int)
                self.patches_by_season[s_int] = ["All Patches"] + s_patches
        else:
            self.seasons = [(16, "Season 16 (2026)"), (15, "Season 15 (2025)")]
            self.patches_by_season = {16: ["All Patches"], 15: ["All Patches"]}

        if not self.drafts.empty and "patch" in self.drafts.columns:
            self.drafts["_season"] = self.drafts["patch"].map(patch_season)
            self.drafts["_canon_patch"] = self.drafts["patch"].map(lambda p: _safe_canonical_patch(p) or str(p))

        self.games = self._prepare_games_frame(self.games)

    @staticmethod
    def _prepare_games_frame(df: pd.DataFrame) -> pd.DataFrame:
        """Annotates loaded games DataFrame with _season and _canon_patch columns."""
        if not df.empty and "patch" in df.columns:
            df["_season"] = df["patch"].map(patch_season)
            df["_canon_patch"] = df["patch"].map(lambda p: _safe_canonical_patch(p) or str(p))
        return df

    def _filter_season(self, df: pd.DataFrame, season: int) -> pd.DataFrame:
        """Filters DataFrame by season using precomputed '_season' column if present, falling back to patch_season."""
        if df.empty:
            return df.copy()
        if "_season" in df.columns:
            filtered = df[df["_season"] == season]
        elif "patch" in df.columns:
            filtered = df[df["patch"].map(patch_season) == season]
        else:
            return df.copy()
        return filtered.copy() if not filtered.empty else df.copy()

    # ── Filters & Metadata ───────────────────────────────────────────────────
    def get_filter_options(self) -> FilterOptionsResponse:
        season_opts = [SeasonOption(id=s[0], label=s[1]) for s in self.seasons]
        patch_map = {str(k): v for k, v in self.patches_by_season.items()}
        champ_items = [
            ChampionRosterItem(
                name=c,
                icon_url=self.ddragon.get_icon_url(c),
                roles=list(self.roles.get(c, ())),
            )
            for c in self.all_champions
        ]
        return FilterOptionsResponse(
            seasons=season_opts,
            leagues=["All Major"] + MAJOR_LEAGUES,
            patches=patch_map,
            champions=champ_items,
        )

    # ── Role Meta Bento ──────────────────────────────────────────────────────
    def get_role_meta(self, season: int = 16, league: str = "All Major", patch: str = "All Patches") -> RoleMetaResponse:
        norm_patch = "All Patches" if _is_all_patches(patch) else (_safe_canonical_patch(patch) or str(patch).strip())
        cache_key = (season, str(league).strip(), norm_patch)
        if cache_key in self._meta_cache:
            return self._meta_cache[cache_key]

        season_df = self._filter_season(self.pro_all, season)

        meta_df = season_df.copy()
        if league != "All Major":
            meta_df = meta_df[meta_df["league"] == league]
        else:
            major_matches = meta_df[meta_df["league"].isin(MAJOR_LEAGUES)]
            if not major_matches.empty:
                meta_df = major_matches

        target_patch = _safe_canonical_patch(patch)
        if not _is_all_patches(patch) and target_patch is None:
            # Malformed patch query (e.g. "invalid") -> pass empty DataFrame
            meta_df = meta_df.iloc[0:0]
            role_meta_patch = "All Patches"
        else:
            role_meta_patch = patch

        raw_metas = StatsAnalyzer.generate_role_meta(
            meta_df,
            self.roles,
            patch=role_meta_patch,
            min_champs=5,
            include_all=True,
        )
        columns = []
        for rdata in raw_metas:
            champ_items = [
                RoleMetaItem(
                    rank=idx,
                    champion=c["champion"],
                    icon_url=self.ddragon.get_icon_url(c["champion"]),
                    presence=_safe_float(c.get("presence"), 0.0),
                    winrate=_safe_float(c.get("winrate"), 0.0),
                    games=_safe_int(c.get("games"), 0),
                    score=_safe_float(c.get("score"), 0.0),
                    wins=_safe_int(c.get("wins"), 0),
                    losses=_safe_int(c.get("losses"), 0),
                )
                for idx, c in enumerate(rdata.get("champions", []), 1)
            ]
            columns.append(
                RoleMetaColumn(
                    role_key=rdata["role_key"],
                    label=rdata["label"],
                    champions=champ_items,
                )
            )

        resp = RoleMetaResponse(season=season, league=league, patch=patch, roles=columns)
        if len(self._meta_cache) >= 256:
            self._meta_cache.pop(next(iter(self._meta_cache)))
        self._meta_cache[cache_key] = resp
        return resp

    # ── Why-Meta Champion Detail Drawer ──────────────────────────────────────
    def get_champion_detail(
        self,
        champion: str,
        season: int = 16,
        league: str = "All Major",
        patch: str = "All Patches",
        role: str | None = None,
    ) -> ChampionDetailResponse:
        season_df = self._filter_season(self.pro_all, season)

        meta_df = season_df.copy()
        if league != "All Major":
            meta_df = meta_df[meta_df["league"] == league]

        assigned_roles = self.roles.get(champion, ())
        primary_role = role or (assigned_roles[0].upper() if assigned_roles else "FLEX")

        target_patch = _safe_canonical_patch(patch)
        explainer_patch = patch if _is_all_patches(patch) or target_patch is not None else "All Patches"
        try:
            bullets = ChampionExplainer.explain_meta_champion(
                champion,
                explainer_patch,
                None if league == "All Major" else league,
                meta_df,
                self.drafts,
                self.changes,
                self.roles,
            )
        except Exception:
            logging.exception("Failed to explain meta champion %s", champion)
            bullets = []

        tactical_drivers = [b for b in bullets if not b.startswith("Synergy with:")]
        synergy_profile = [b for b in bullets if b.startswith("Synergy with:")]

        # Query telemetry for KPI badges strictly scoped to meta_df and patch
        if _is_all_patches(patch):
            c_stats = meta_df[meta_df["champion"] == champion]
        else:
            if target_patch is None:
                c_stats = meta_df.iloc[0:0]
            else:
                patch_col = meta_df["_canon_patch"] if "_canon_patch" in meta_df.columns else meta_df["patch"].map(canonical_patch)
                c_stats = meta_df[
                    (meta_df["champion"] == champion)
                    & (patch_col == target_patch)
                ]

        if not c_stats.empty:
            c_coll = StatsAnalyzer.collapse_stats(c_stats)
            c_row = c_coll.iloc[0]
            pres_val = _safe_float(c_row.get("presence"), 0.0)
            wr_val = _safe_float(c_row.get("winrate"), 0.5)
            games_val = _safe_int(c_row.get("games_played"), 0)
            gd15_val = _safe_float(c_row.get("avg_gd15"), 0.0)
            dpm_val = _safe_float(c_row.get("avg_dpm"), 0.0)
            wins_val = _safe_int(c_row.get("wins"), 0)
            if games_val == 0:
                wr_val = 0.0
                wins_val = 0
                losses_val = 0
            else:
                losses_val = max(0, games_val - wins_val)
        else:
            pres_val, wr_val, games_val, gd15_val, dpm_val, wins_val, losses_val = 0.0, 0.0, 0, 0.0, 0.0, 0, 0

        # Patch notes
        patch_notes = []
        if not self.changes.empty:
            c_changes = self.changes[self.changes["champion"] == champion]
            if season:
                c_changes = self._filter_season(c_changes, season) if "_season" in c_changes.columns or "patch" in c_changes.columns else c_changes
            selected = ChampionExplainer.select_patch_notes(champion, explainer_patch, c_changes, limit=4)
            patch_notes = [
                PatchNoteItem(
                    patch=item["patch"],
                    category=item["category"],
                    detail=item["detail"],
                )
                for item in selected
            ]

        # Empirical lane counters
        counters = []
        c_counters = MLEngine.get_top_counters(champion, role=primary_role.lower() if primary_role else None, top_n=3)
        if not c_counters:
            c_counters = MLEngine.get_top_counters(champion, role=None, min_games=3, top_n=3)
        for cnt in c_counters:
            opp_name = cnt.get("opponent", cnt.get("champion", "Unknown"))
            g_cnt = _safe_int(cnt.get("games"), 0)
            opp_wr = _safe_float(cnt.get("opponent_winrate"), 0.5)
            w_cnt = _safe_int(cnt.get("wins"), round(opp_wr * g_cnt))
            l_cnt = _safe_int(cnt.get("losses"), max(0, g_cnt - w_cnt))
            counters.append(
                LaneCounterItem(
                    opponent=opp_name,
                    opponent_icon=self.ddragon.get_icon_url(opp_name),
                    role=str(cnt.get("role", primary_role)).upper(),
                    opponent_winrate=opp_wr,
                    opponent_gd15=_safe_float(cnt.get("opponent_gd15"), 0.0),
                    games=g_cnt,
                    wins=w_cnt,
                    losses=l_cnt,
                )
            )

        if self.games.empty:
            self.games = self._prepare_games_frame(self.repo.load_games())

        recent_games = self.select_recent_games(
            champion,
            season,
            league,
            patch,
            self.games,
            limit=8,
        )

        # Top teammate synergies
        top_synergies = [
            TeammateSynergyItem(
                teammate=s["teammate"],
                teammate_icon=self.ddragon.get_icon_url(s["teammate"]),
                winrate=_safe_float(s["winrate"], 0.0),
                wr_lift=_safe_float(s["wr_lift"], 0.0),
                games=_safe_int(s["games"], 0),
            )
            for s in MLEngine.get_top_synergies(champion, top_n=3)
        ]

        # Patch-by-patch telemetry trendline
        patch_trend: list[PatchTrendItem] = []
        champ_meta_rows = meta_df[meta_df["champion"] == champion]
        if not champ_meta_rows.empty:
            by_patch = (
                champ_meta_rows.groupby("patch", as_index=False)
                .agg(
                    games_played=("games_played", "sum"),
                    wins=("wins", "sum"),
                    bans=("bans", "sum"),
                    total_games=("total_games", "sum"),
                )
                .assign(winrate=lambda d: d["wins"] / d["games_played"].clip(lower=1))
                .assign(presence=lambda d: (d["games_played"] + d["bans"]) / d["total_games"].clip(lower=1))
            )
            by_patch["_sort_key"] = by_patch["patch"].map(patch_sort_key)
            by_patch = by_patch.sort_values("_sort_key").drop(columns=["_sort_key"])
            for _, row in by_patch.iterrows():
                patch_trend.append(
                    PatchTrendItem(
                        patch=str(row["patch"]),
                        winrate=_safe_float(row["winrate"], 0.0),
                        presence=_safe_float(row["presence"], 0.0),
                        games_played=_safe_int(row["games_played"], 0),
                    )
                )

        return ChampionDetailResponse(
            champion=champion,
            icon_url=self.ddragon.get_icon_url(champion),
            primary_role=primary_role,
            season=season,
            league=league,
            patch=patch,
            kpi={
                "total_games": games_val,
                "winrate": wr_val,
                "wins": wins_val,
                "losses": losses_val,
                "gd15": gd15_val,
                "dpm": dpm_val,
                "presence": pres_val,
            },
            tactical_drivers=tactical_drivers,
            synergy_profile=synergy_profile,
            patch_notes=patch_notes,
            counters=counters,
            recent_games=recent_games,
            top_synergies=top_synergies,
            patch_trend=patch_trend,
        )

    @staticmethod
    def select_recent_games(
        champion: str,
        season: int | None,
        league: str | None,
        patch: str | None,
        games_df: pd.DataFrame | None,
        limit: int = 8,
    ) -> list[RecentGameItem]:
        """Returns up to `limit` newest games matching champion, season, league, and patch filters."""
        if games_df is None or getattr(games_df, "empty", True):
            return []

        df = games_df[games_df["champion"] == champion]
        if df.empty:
            return []

        if season is not None:
            if "_season" in df.columns:
                df = df[df["_season"] == season]
            elif "patch" in df.columns:
                df = df[df["patch"].map(patch_season) == season]
            if df.empty:
                return []

        if league and league not in ("All Major", "All", "all"):
            df = df[df["league"] == league]
            if df.empty:
                return []

        if patch and not _is_all_patches(patch):
            tp = _safe_canonical_patch(patch)
            if tp is None:
                return []
            if "_canon_patch" in df.columns:
                df = df[df["_canon_patch"] == tp]
            elif "patch" in df.columns:
                df = df[df["patch"].map(lambda p: _safe_canonical_patch(p) or str(p)) == tp]
            if df.empty:
                return []

        if "date" in df.columns:
            df = df.sort_values("date", ascending=False)

        out: list[RecentGameItem] = []
        for _, r in df.head(limit).iterrows():
            out.append(
                RecentGameItem(
                    date=str(r.get("date", ""))[:10],
                    league=str(r.get("league", "")),
                    patch=str(r.get("_canon_patch") or r.get("patch", "")),
                    playername=str(r.get("playername", "")),
                    teamname=str(r.get("teamname", "")),
                    opponent_team=str(r.get("opponent_team", "")),
                    result=_safe_int(r.get("result"), 0),
                    kills=_safe_int(r.get("kills"), 0),
                    deaths=_safe_int(r.get("deaths"), 0),
                    assists=_safe_int(r.get("assists"), 0),
                )
            )
        return out

    # ── Live Draft Assistant ─────────────────────────────────────────────────
    def evaluate_draft(self, req: DraftEvaluateRequest) -> DraftEvaluateResponse:
        season_pro = self._filter_season(self.pro_all, req.season)
        season_drafts = self._filter_season(self.drafts, req.season)

        # Subset by patch
        target_patch = _safe_canonical_patch(req.patch)
        if target_patch is not None:
            patch_col_st = season_pro["_canon_patch"] if "_canon_patch" in season_pro.columns else season_pro["patch"].map(canonical_patch)
            st_match = season_pro[patch_col_st == target_patch]
            st_df = st_match.copy() if not st_match.empty else season_pro.copy()

            patch_col_dr = season_drafts["_canon_patch"] if "_canon_patch" in season_drafts.columns else season_drafts["patch"].map(canonical_patch)
            dr_match = season_drafts[patch_col_dr == target_patch]
            dr_df = dr_match.copy() if not dr_match.empty else season_drafts.copy()
        else:
            st_df = season_pro.copy()
            dr_df = season_drafts.copy()

        # Subset by league
        if req.league != "All Major":
            st_sub = st_df[st_df["league"] == req.league]
            dr_sub = dr_df[dr_df["league"] == req.league]
            if not st_sub.empty:
                st_df = st_sub.copy()
            if not dr_sub.empty:
                dr_df = dr_sub.copy()
        else:
            major_st = st_df[st_df["league"].isin(MAJOR_LEAGUES)]
            if not major_st.empty:
                st_df = major_st.copy()
            major_dr = dr_df[dr_df["league"].isin(MAJOR_LEAGUES)]
            if not major_dr.empty:
                dr_df = major_dr.copy()

        st_df = StatsAnalyzer.collapse_stats(st_df)

        blue_dict = {f"ban{i}": req.blue.get(f"ban{i}") for i in range(1, 6)}
        blue_dict.update({f"pick{i}": req.blue.get(f"pick{i}") for i in range(1, 6)})
        red_dict = {f"ban{i}": req.red.get(f"ban{i}") for i in range(1, 6)}
        red_dict.update({f"pick{i}": req.red.get(f"pick{i}") for i in range(1, 6)})

        turn_info = DraftEngine.current_turn_info(req.first_side, blue_dict, red_dict)
        taken = {v for v in {**blue_dict, **red_dict}.values() if v} | set(req.fearless_locked)

        # Role assignments with canonical role keys (TOP, JG, MID, ADC, SUP)
        blue_picks = [blue_dict.get(f"pick{i}") for i in range(1, 6) if blue_dict.get(f"pick{i}")]
        red_picks = [red_dict.get(f"pick{i}") for i in range(1, 6) if red_dict.get(f"pick{i}")]

        role_norm = {"top": "TOP", "jng": "JG", "mid": "MID", "bot": "ADC", "sup": "SUP"}
        b_raw_assigned = DraftEngine.assign_team_roles(blue_picks, self.roles)
        r_raw_assigned = DraftEngine.assign_team_roles(red_picks, self.roles)
        b_roles_assigned = [(role_norm.get(r.lower(), r.upper()), c) for r, c in b_raw_assigned]
        r_roles_assigned = [(role_norm.get(r.lower(), r.upper()), c) for r, c in r_raw_assigned]

        # Override if user customized role order via drag-and-drop or manual swap
        if req.blue_role_order and len(req.blue_role_order) == len(blue_picks):
            b_roles_assigned = list(zip([role_norm.get(r.lower(), r.upper()) for r in req.blue_role_order], blue_picks))
        if req.red_role_order and len(req.red_role_order) == len(red_picks):
            r_roles_assigned = list(zip([role_norm.get(r.lower(), r.upper()) for r in req.red_role_order], red_picks))

        blue_role_map = {r: c for r, c in b_roles_assigned}
        red_role_map = {r: c for r, c in r_roles_assigned}

        # Recommendations
        recommendations = []
        if not turn_info["complete"]:
            open_roles = DraftEngine.target_open_roles(
                turn_info["action"], turn_info["side"], blue_dict, red_dict, self.roles
            )
            fp_rates = DraftEngine.first_pick_rates(dr_df)
            is_fp = (
                turn_info["action"] == "pick"
                and turn_info["side"] == req.first_side
                and turn_info["n"] == 1
            )
            act_side = turn_info["side"]
            act_act = turn_info["action"]
            act_n = turn_info["n"]
            league_arg = None if req.league == "All Major" else req.league

            ally_picks = blue_picks if act_side == "Blue" else red_picks
            enemy_picks = red_picks if act_side == "Blue" else blue_picks

            raw_suggs = DraftEngine.suggest_next(
                taken,
                st_df,
                first_pick=is_fp,
                first_pick_rate=fp_rates,
                open_roles=open_roles,
                champ_roles=self.roles,
                n=5,
                action=act_act,
                side=act_side,
                ally_picks=ally_picks,
                enemy_picks=enemy_picks,
            )

            for idx, (c_name, presence_val, reason_str) in enumerate(raw_suggs, 1):
                if act_act == "pick" and act_side == "Blue" and act_n == 1 and idx == 1:
                    tier = "major-blue"
                    badge = "1ST PICK"
                elif act_act == "pick" and act_side == "Red" and act_n in (1, 2) and idx in (1, 2):
                    tier = "major-red"
                    badge = f"R{act_n} PICK"
                else:
                    tier = "minor"
                    badge = f"REC #{idx}"

                why_reasons = []
                why_patch = target_patch or ("All Patches" if _is_all_patches(req.patch) else "All Patches")
                try:
                    why_reasons = ChampionExplainer.draft_recommendation_reasons(
                        c_name,
                        why_patch,
                        league_arg,
                        st_df,
                        dr_df,
                        self.changes,
                        self.roles,
                    )[:2]
                except Exception:
                    logging.exception("Failed to generate draft recommendation reasons for %s", c_name)

                recommendations.append(
                    DraftRecommendationItem(
                        champion=c_name,
                        icon_url=self.ddragon.get_icon_url(c_name),
                        presence=_safe_float(presence_val, 0.0),
                        reason=reason_str,
                        rank=idx,
                        tier=tier,
                        badge=badge,
                        why=why_reasons,
                    )
                )

        has_10_picks = len(blue_picks) == 5 and len(red_picks) == 5
        is_complete = bool(turn_info["complete"] and has_10_picks)

        # Baseline Win probability
        if has_10_picks:
            win_prob = {
                "blue": 0.50,
                "red": 0.50,
                "blue_win_prob": 50,
                "red_win_prob": 50,
                "favored_side": "Even",
                "is_calibrated_ml": False,
            }
        elif len(blue_picks) > 0 or len(red_picks) > 0:
            win_prob = DraftEngine.calculate_live_win_probability(
                blue_picks,
                red_picks,
                stats_df=st_df,
                champ_roles=self.roles,
            )
        else:
            win_prob = {
                "blue": 0.50,
                "red": 0.50,
                "blue_win_prob": 50,
                "red_win_prob": 50,
                "favored_side": "Even",
                "is_calibrated_ml": False,
            }

        # Completed draft analysis & tactical relationship web (triggered whenever 10 picks are locked)
        verdict = None
        relationships = None

        if has_10_picks:
            verdict = DraftEngine.analyze_completed_draft(
                blue_picks,
                red_picks,
                stats_df=st_df,
                champ_roles=self.roles,
                blue_roles=blue_role_map,
                red_roles=red_role_map,
            )
            relationships = MatchupEngine.analyze_relationships(
                blue_picks,
                red_picks,
                blue_roles=blue_role_map,
                red_roles=red_role_map,
                stats_df=st_df,
                drafts_df=dr_df,
                champ_roles=self.roles,
            )

            # Synchronize win_prob with composite role-aware verdict
            if verdict and "blue_win_prob" in verdict:
                b_pct = int(verdict["blue_win_prob"])
                r_pct = int(verdict["red_win_prob"])
                favored_side = verdict.get("favored_side", "Even")
                win_prob = {
                    "blue": b_pct / 100.0,
                    "red": r_pct / 100.0,
                    "blue_win_prob": b_pct,
                    "red_win_prob": r_pct,
                    "favored_side": favored_side,
                    "is_calibrated_ml": bool(verdict.get("ml_available", True)),
                }

            # Enrich relationships with champion icon URLs for SVG canvas and cards
            if relationships:
                for node in relationships.get("blue_nodes", []):
                    node["icon_url"] = self.ddragon.get_icon_url(node["champion"])
                for node in relationships.get("red_nodes", []):
                    node["icon_url"] = self.ddragon.get_icon_url(node["champion"])
                for edge in relationships.get("counter_edges", []):
                    edge["source_icon"] = self.ddragon.get_icon_url(edge["source"])
                    edge["target_icon"] = self.ddragon.get_icon_url(edge["target"])
                for edge in relationships.get("synergy_edges", []):
                    edge["champ_a_icon"] = self.ddragon.get_icon_url(edge["champ_a"])
                    edge["champ_b_icon"] = self.ddragon.get_icon_url(edge["champ_b"])
                for lane in relationships.get("lane_matchups", []):
                    lane["blue_icon"] = self.ddragon.get_icon_url(lane["blue_champion"])
                    lane["red_icon"] = self.ddragon.get_icon_url(lane["red_champion"])

        blue_role_items = [
            AssignedRoleItem(
                slot=f"BP{i+1}",
                champion=c,
                role=r.upper(),
                icon_url=self.ddragon.get_icon_url(c),
            )
            for i, (r, c) in enumerate(b_roles_assigned)
        ]
        red_role_items = [
            AssignedRoleItem(
                slot=f"RP{i+1}",
                champion=c,
                role=r.upper(),
                icon_url=self.ddragon.get_icon_url(c),
            )
            for i, (r, c) in enumerate(r_roles_assigned)
        ]

        return DraftEvaluateResponse(
            current_turn=turn_info,
            win_probability=win_prob,
            recommendations=recommendations,
            blue_roles=blue_role_items,
            red_roles=red_role_items,
            is_complete=is_complete,
            verdict=verdict,
            relationships=relationships,
        )

    # ── Pro Match Draft Presets ──────────────────────────────────────────────
    @staticmethod
    def _get_tournament_category(lg: str) -> str:
        lg_up = lg.upper()
        if lg_up in ("WLDS", "WORLDS"):
            return "WORLDS"
        if lg_up == "MSI":
            return "MSI"
        if lg_up in ("FST", "FIRST STAND"):
            return "FIRST STAND"
        if lg_up == "EWC":
            return "EWC"
        if lg_up in ("LCK", "LPL", "LEC", "LCS"):
            return lg_up
        return "REGIONAL"

    def _build_preset_index(
        self, season: int
    ) -> tuple[list[str], list[DraftPresetSummary], dict[str, tuple[str, int, tuple[str, ...]]]]:
        """Builds and caches a sorted summary index per season without running role assignment."""
        if season in self._preset_index_cache:
            return self._preset_index_cache[season]

        if self.drafts.empty:
            empty_res: tuple[list[str], list[DraftPresetSummary], dict[str, tuple[str, int, tuple[str, ...]]]] = ([], [], {})
            self._preset_index_cache[season] = empty_res
            return empty_res

        season_df = self._filter_season(self.drafts, season)
        if season_df.empty:
            season_df = self.drafts.copy()

        required_cols = [f"ban{i}" for i in range(1, 6)] + [f"pick{i}" for i in range(1, 6)]
        clean_df = season_df.dropna(subset=required_cols + ["teamname"]).copy()
        if "date" in clean_df.columns:
            clean_df = clean_df.sort_values("date", ascending=True, kind="mergesort")

        games: dict[str, dict[str, Any]] = {}
        ordered_gids: list[str] = []
        for _, row in clean_df.iterrows():
            gid = str(row["gameid"])
            side = str(row["side"]).strip().capitalize()
            if gid not in games:
                games[gid] = {"Blue": None, "Red": None}
                ordered_gids.append(gid)
            games[gid][side] = row

        if not self.brackets:
            self.brackets = self.repo.load_match_brackets()

        series_tracker: dict[tuple[str, str, frozenset[str]], int] = {}
        prev_series_key = None
        current_game_num = 0
        series_gids: list[str] = []

        entries: list[tuple[DraftPresetSummary, int, str]] = []
        meta_by_gid: dict[str, tuple[str, int, tuple[str, ...]]] = {}

        for gid in ordered_gids:
            gdata = games[gid]
            b, r = gdata["Blue"], gdata["Red"]
            if b is None or r is None:
                continue

            b_team = str(b["teamname"]).strip()
            r_team = str(r["teamname"]).strip()
            lg = str(b["league"]).strip()
            pt = _safe_canonical_patch(b["patch"]) or str(b["patch"]).strip()
            raw_split = b.get("split")
            split_str = "" if raw_split is None or pd.isna(raw_split) else str(raw_split).strip()
            is_playoffs = _safe_int(b.get("playoffs"), 0) == 1
            raw_date = b.get("date")
            date_str = "" if raw_date is None or pd.isna(raw_date) else str(raw_date).strip()

            pair = frozenset([b_team, r_team])
            series_key = (lg, pt, pair)

            if series_key == prev_series_key:
                current_game_num += 1
            else:
                current_game_num = 1
                series_gids = []
            prev_series_key = series_key

            explicit_game = _safe_int(b.get("game"), 0)
            game_num = explicit_game if explicit_game > 0 else current_game_num

            set_instance = series_tracker.get(series_key, 0)
            if current_game_num == 1:
                set_instance += 1
                series_tracker[series_key] = set_instance

            set_prefix = f"Set {set_instance} " if set_instance > 1 else ""
            bracket_stage = self.brackets.get(gid, "")
            if bracket_stage:
                stage_label = bracket_stage
            else:
                stage_parts: list[str] = []
                if split_str:
                    stage_parts.append(split_str)
                if is_playoffs and "playoff" not in split_str.lower() and "final" not in split_str.lower():
                    stage_parts.append("Playoffs")
                stage_label = " ".join(stage_parts)
            header_tag = f"{lg} {pt} · {stage_label}" if stage_label else f"{lg} {pt}"
            game_label = f"[{header_tag}] {b_team} vs {r_team} — {set_prefix}Game {game_num}"
            cat = self._get_tournament_category(lg)

            summary = DraftPresetSummary(
                game_id=gid,
                label=game_label,
                league=lg,
                tournament_category=cat,
                patch=pt,
                split=split_str,
                playoffs=is_playoffs,
                stage=stage_label,
                blue_team=b_team,
                red_team=r_team,
            )
            entries.append((summary, game_num, date_str))
            meta_by_gid[gid] = (game_label, game_num, tuple(series_gids))
            series_gids.append(gid)

        prio_map = {
            "WORLDS": 100,
            "MSI": 90,
            "FIRST STAND": 80,
            "EWC": 70,
            "LCK": 60,
            "LPL": 50,
            "LEC": 40,
            "LCS": 30,
            "REGIONAL": 10,
        }
        marquee_teams = {
            "T1", "Gen.G", "Gen.G eSports", "Bilibili Gaming", "Hanwha Life Esports",
            "G2 Esports", "Top Esports", "Weibo Gaming", "Team Liquid", "Dplus KIA",
            "JD Gaming", "FlyQuest", "Fnatic", "Cloud9", "Movistar KOI", "Karmine Corp"
        }

        def match_sort_key(entry: tuple[DraftPresetSummary, int, str]):
            m, g_num, d_str = entry
            base_prio = prio_map.get(m.tournament_category, 10)
            team_bonus = (
                20
                if (m.blue_team in marquee_teams and m.red_team in marquee_teams)
                else (10 if (m.blue_team in marquee_teams or m.red_team in marquee_teams) else 0)
            )
            try:
                p_sort = patch_sort_key(m.patch)
            except (ValueError, TypeError):
                p_sort = (0, 0)
            return (base_prio + team_bonus, p_sort, d_str, -g_num)

        entries.sort(key=match_sort_key, reverse=True)
        summaries = [e[0] for e in entries]
        distinct_leagues = sorted(list({m.league for m in summaries}))

        cached = (distinct_leagues, summaries, meta_by_gid)
        self._preset_index_cache[season] = cached
        return cached

    def get_draft_presets(
        self,
        season: int = 16,
        category: str = "ALL",
        q: str = "",
        offset: int = 0,
        limit: int = 100,
    ) -> DraftPresetsResponse:
        """Returns a paginated slice of filtered historical match summaries for the given season."""
        distinct_leagues, summaries, _ = self._build_preset_index(season)
        if not summaries:
            return DraftPresetsResponse(season=season, total_count=0, leagues=distinct_leagues, presets=[])

        cat_up = (category or "ALL").strip().upper()
        q_norm = (q or "").strip().lower()
        non_regional = {"WORLDS", "MSI", "FIRST STAND", "EWC", "LCK", "LPL", "LEC", "LCS"}

        filtered: list[DraftPresetSummary] = []
        for item in summaries:
            if cat_up != "ALL":
                item_cat = item.tournament_category.upper()
                if cat_up == "REGIONAL":
                    if item_cat in non_regional:
                        continue
                elif item_cat != cat_up:
                    continue

            if q_norm:
                if (
                    q_norm not in item.label.lower()
                    and q_norm not in item.blue_team.lower()
                    and q_norm not in item.red_team.lower()
                    and q_norm not in item.patch.lower()
                ):
                    continue

            filtered.append(item)

        page = filtered[offset : offset + limit]
        return DraftPresetsResponse(
            season=season,
            total_count=len(filtered),
            leagues=distinct_leagues,
            presets=page,
        )

    def get_draft_preset_detail(self, game_id: str) -> DraftPresetItem | None:
        """Builds one full role-sorted DraftPresetItem for a single game_id, or None if missing."""
        if self.drafts.empty or not game_id:
            return None

        gid_str = str(game_id)
        game_rows = self.drafts[self.drafts["gameid"].astype(str) == gid_str]
        if game_rows.empty:
            return None

        required_cols = [f"ban{i}" for i in range(1, 6)] + [f"pick{i}" for i in range(1, 6)]
        game_rows = game_rows.dropna(subset=required_cols + ["teamname"])
        if game_rows.empty:
            return None

        sides: dict[str, Any] = {}
        for _, row in game_rows.iterrows():
            side = str(row["side"]).strip().capitalize()
            sides[side] = row

        b, r = sides.get("Blue"), sides.get("Red")
        if b is None or r is None:
            return None

        b_team = str(b["teamname"]).strip()
        r_team = str(r["teamname"]).strip()
        lg = str(b["league"]).strip()
        pt = _safe_canonical_patch(b["patch"]) or str(b["patch"]).strip()
        try:
            season = int(b["_season"]) if "_season" in b and pd.notna(b["_season"]) else patch_season(pt)
        except Exception:
            season = patch_season(pt)

        _, _, meta_by_gid = self._build_preset_index(season)
        game_label, game_num, earlier_gids = meta_by_gid.get(
            gid_str, (f"[{lg} {pt}] {b_team} vs {r_team} — Game 1", 1, ())
        )

        b_raw_picks = [str(b[f"pick{i}"]) for i in range(1, 6)]
        r_raw_picks = [str(r[f"pick{i}"]) for i in range(1, 6)]

        earlier_picks: list[str] = []
        earlier_sides: dict[str, str] = {}
        if earlier_gids:
            seen_earlier: set[str] = set()
            earlier_df = self.drafts[self.drafts["gameid"].astype(str).isin(earlier_gids)]
            by_gid: dict[str, list[Any]] = {}
            for _, erow in earlier_df.iterrows():
                by_gid.setdefault(str(erow["gameid"]), []).append(erow)
            for egid in earlier_gids:
                for erow in by_gid.get(egid, []):
                    erow_side = str(erow.get("side", "")).strip().capitalize()
                    for i in range(1, 6):
                        champ = erow.get(f"pick{i}")
                        if champ and pd.notna(champ):
                            c_str = str(champ).strip()
                            if c_str and c_str not in seen_earlier:
                                seen_earlier.add(c_str)
                                earlier_picks.append(c_str)
                                if erow_side in ("Blue", "Red"):
                                    earlier_sides[c_str] = erow_side

        own_picks = set(b_raw_picks) | set(r_raw_picks)
        is_non_fearless = bool(own_picks & set(earlier_picks))
        fearless_locked = [] if is_non_fearless else earlier_picks
        fearless_locked_sides = {} if is_non_fearless else earlier_sides

        b_assigned = DraftEngine.assign_team_roles(b_raw_picks, self.roles)
        r_assigned = DraftEngine.assign_team_roles(r_raw_picks, self.roles)

        blue_slots = {f"ban{i}": str(b[f"ban{i}"]) for i in range(1, 6)}
        for i, (_, c) in enumerate(b_assigned, 1):
            blue_slots[f"pick{i}"] = c

        red_slots = {f"ban{i}": str(r[f"ban{i}"]) for i in range(1, 6)}
        for i, (_, c) in enumerate(r_assigned, 1):
            red_slots[f"pick{i}"] = c

        winner = "Blue" if _safe_int(b.get("result"), 0) == 1 else "Red"
        first_side = "Red" if str(r.get("firstPick")) in ("1", "1.0", "True") else "Blue"
        cat = self._get_tournament_category(lg)
        raw_split = b.get("split")
        split_str = "" if raw_split is None or pd.isna(raw_split) else str(raw_split).strip()
        is_playoffs = _safe_int(b.get("playoffs"), 0) == 1
        bracket_stage = self.brackets.get(gid_str, "")
        if bracket_stage:
            stage_label = bracket_stage
        else:
            stage_parts: list[str] = []
            if split_str:
                stage_parts.append(split_str)
            if is_playoffs and "playoff" not in split_str.lower() and "final" not in split_str.lower():
                stage_parts.append("Playoffs")
            stage_label = " ".join(stage_parts)

        return DraftPresetItem(
            game_id=gid_str,
            label=game_label,
            season=season,
            league=lg,
            tournament_category=cat,
            patch=pt,
            split=split_str,
            playoffs=is_playoffs,
            stage=stage_label,
            game_number=game_num,
            blue_team=b_team,
            red_team=r_team,
            first_side=first_side,
            winner=winner,
            blue=blue_slots,
            red=red_slots,
            blue_roles=["TOP", "JG", "MID", "ADC", "SUP"],
            red_roles=["TOP", "JG", "MID", "ADC", "SUP"],
            fearless_locked=fearless_locked,
            fearless_locked_sides=fearless_locked_sides,
        )

    # ── Scouting Console ─────────────────────────────────────────────────────
    def get_scout_detail(self, champion: str, season: int = 16) -> ChampionScoutResponse:
        season_pro = self._filter_season(self.pro_all, season)

        champ_data = season_pro[season_pro["champion"] == champion]
        if not champ_data.empty:
            c_coll = StatsAnalyzer.collapse_stats(champ_data)
            c_row = c_coll.iloc[0]
            total_games = _safe_int(c_row.get("games_played"), 0)
            pro_wr = _safe_float(c_row.get("winrate"), 0.5)
            avg_gd15 = _safe_float(c_row.get("avg_gd15"), 0.0)
            avg_dpm = _safe_float(c_row.get("avg_dpm"), 0.0)
            peak_presence = _safe_float(champ_data["presence"].max() if "presence" in champ_data.columns else 0.0, 0.0)
        else:
            total_games, pro_wr, avg_gd15, avg_dpm, peak_presence = 0, 0.5, 0.0, 0.0, 0.0

        # 10-Axis Ratings
        ratings = []
        prof = MLEngine.get_empirical_profile(champion)
        if prof:
            axis_defs = [
                ("laning", "Laning Prowess"),
                ("teamfight", "Teamfight Impact"),
                ("waveclear", "Waveclear / Macro"),
                ("scaling", "Late-Game Scaling"),
                ("burst", "Burst Damage"),
                ("dps", "Sustained DPS"),
                ("tankiness", "Survivability"),
                ("engage", "Hard CC / Engage"),
                ("pick_potential", "Pick Threat"),
                ("mobility", "Mobility / Safety"),
            ]
            for a_key, a_lbl in axis_defs:
                ratings.append(RatingAxisItem(axis=a_key, label=a_lbl, score=_safe_int(prof.get(a_key, 5), 5)))

        # Top counters
        top_counters = []
        for c in MLEngine.get_top_counters(champion, top_n=3):
            g_cnt = _safe_int(c.get("games"), 0)
            opp_wr = _safe_float(c.get("opponent_winrate"), 0.5)
            w_cnt = _safe_int(c.get("wins"), round(opp_wr * g_cnt))
            l_cnt = _safe_int(c.get("losses"), max(0, g_cnt - w_cnt))
            top_counters.append(
                LaneCounterItem(
                    opponent=c["opponent"],
                    opponent_icon=self.ddragon.get_icon_url(c["opponent"]),
                    role=c["role"].upper(),
                    opponent_winrate=opp_wr,
                    opponent_gd15=_safe_float(c.get("opponent_gd15"), 0.0),
                    games=g_cnt,
                    wins=w_cnt,
                    losses=l_cnt,
                )
            )

        # Top synergies
        top_synergies = []
        for s in MLEngine.get_top_synergies(champion, top_n=3):
            top_synergies.append(
                TeammateSynergyItem(
                    teammate=s["teammate"],
                    teammate_icon=self.ddragon.get_icon_url(s["teammate"]),
                    winrate=_safe_float(s["winrate"], 0.0),
                    wr_lift=_safe_float(s["wr_lift"], 0.0),
                    games=_safe_int(s["games"], 0),
                )
            )

        # Patch notes
        patch_notes = []
        if not self.changes.empty:
            c_changes = self.changes[self.changes["champion"] == champion]
            if season:
                c_changes = self._filter_season(c_changes, season) if "_season" in c_changes.columns or "patch" in c_changes.columns else c_changes
            selected = ChampionExplainer.select_patch_notes(champion, "All Patches", c_changes, limit=4)
            patch_notes = [
                PatchNoteItem(
                    patch=item["patch"],
                    category=item["category"],
                    detail=item["detail"],
                )
                for item in selected
            ]

        # Patch trendline
        patch_trend = []
        if not champ_data.empty:
            by_patch = (
                champ_data.groupby("patch", as_index=False)
                .agg(games_played=("games_played", "sum"), wins=("wins", "sum"), bans=("bans", "sum"), total_games=("total_games", "sum"))
                .assign(winrate=lambda d: d["wins"] / d["games_played"].clip(lower=1))
                .assign(presence=lambda d: (d["games_played"] + d["bans"]) / d["total_games"].clip(lower=1))
            )
            by_patch["_sort_key"] = by_patch["patch"].map(patch_sort_key)
            by_patch = by_patch.sort_values("_sort_key").drop(columns=["_sort_key"])
            for _, row in by_patch.iterrows():
                patch_trend.append(
                    PatchTrendItem(
                        patch=str(row["patch"]),
                        winrate=_safe_float(row["winrate"], 0.0),
                        presence=_safe_float(row["presence"], 0.0),
                        games_played=_safe_int(row["games_played"], 0),
                    )
                )

        return ChampionScoutResponse(
            champion=champion,
            icon_url=self.ddragon.get_icon_url(champion),
            assigned_roles=list(self.roles.get(champion, ())),
            season=season,
            kpi={
                "total_games": total_games,
                "winrate": pro_wr,
                "gd15": avg_gd15,
                "dpm": avg_dpm,
                "peak_presence": peak_presence,
            },
            ratings_10_axis=ratings,
            top_counters=top_counters,
            top_synergies=top_synergies,
            patch_notes=patch_notes,
            patch_trend=patch_trend,
        )

    # ── Team & Player Scouting ───────────────────────────────────────────────
    def _ensure_games_loaded(self) -> pd.DataFrame:
        if self.games.empty:
            self.games = self._prepare_games_frame(self.repo.load_games())
        return self.games

    @staticmethod
    def _filter_scout_league(df: pd.DataFrame, league: str) -> pd.DataFrame:
        if df.empty or not league:
            return df
        norm = str(league).strip()
        if norm.upper() in ("ALL", "ALL MAJOR"):
            return df
        if "league" not in df.columns:
            return df
        return df[df["league"].astype(str).str.lower() == norm.lower()]

    def get_scout_teams(self, season: int = 16, league: str = "ALL") -> TeamListResponse:
        games_df = self._ensure_games_loaded()
        source = games_df if not games_df.empty else self.drafts
        if source.empty or "teamname" not in source.columns:
            return TeamListResponse(season=season, league=league, teams=[])

        scoped = self._filter_season(source, season)
        scoped = self._filter_scout_league(scoped, league)
        if scoped.empty:
            return TeamListResponse(season=season, league=league, teams=[])

        valid = scoped[scoped["teamname"].notna()].copy()
        valid["_team_str"] = valid["teamname"].astype(str).str.strip()
        valid = valid[(valid["_team_str"] != "") & (valid["_team_str"].str.lower() != "unknown") & (valid["_team_str"].str.lower() != "nan")]
        if valid.empty:
            return TeamListResponse(season=season, league=league, teams=[])

        if "gameid" in valid.columns:
            counts = valid.groupby("_team_str")["gameid"].nunique().sort_values(ascending=False)
        else:
            counts = valid["_team_str"].value_counts()

        teams = [str(t) for t in counts.index.tolist()]
        return TeamListResponse(season=season, league=league, teams=teams)

    def _aggregate_draft_champions(self, df: pd.DataFrame, cols: list[str], total_games: int, limit: int = 8) -> list[TeamBanStatItem]:
        if df.empty or total_games <= 0:
            return []
        counts: dict[str, int] = {}
        for col in cols:
            if col not in df.columns:
                continue
            for val in df[col].dropna().astype(str):
                champ = val.strip()
                if not champ or champ.lower() in ("nan", "none", "unknown"):
                    continue
                counts[champ] = counts.get(champ, 0) + 1
        ranked = sorted(counts.items(), key=lambda x: (-x[1], x[0]))[:limit]
        return [
            TeamBanStatItem(
                champion=champ,
                icon_url=self.ddragon.get_icon_url(champ),
                count=cnt,
                rate=round(cnt / total_games, 4),
            )
            for champ, cnt in ranked
        ]

    def get_team_scout(self, team: str, season: int = 16, league: str = "ALL") -> TeamScoutResponse:
        games_df = self._ensure_games_loaded()
        season_games = self._filter_season(games_df, season)
        season_drafts = self._filter_season(self.drafts, season)

        team_query = str(team or "").strip()
        canonical_team = team_query

        # Resolve canonical team name case-insensitively from games or drafts
        for df in (season_games, season_drafts):
            if not df.empty and "teamname" in df.columns and team_query:
                names = df["teamname"].dropna().astype(str).unique().tolist()
                exact = [n for n in names if n == team_query]
                if exact:
                    canonical_team = exact[0]
                    break
                ci = [n for n in names if n.lower() == team_query.lower()]
                if ci:
                    canonical_team = ci[0]
                    break

        team_season_games = (
            season_games[season_games["teamname"].astype(str) == canonical_team]
            if not season_games.empty and "teamname" in season_games.columns
            else pd.DataFrame()
        )
        leagues_played = (
            sorted(team_season_games["league"].dropna().astype(str).unique().tolist())
            if not team_season_games.empty and "league" in team_season_games.columns
            else []
        )

        team_games = self._filter_scout_league(team_season_games, league)

        # Team KPIs & Side Splits (deduplicated per gameid)
        total_games = wins = losses = 0
        blue_games = blue_wins = red_games = red_wins = 0
        if not team_games.empty and "gameid" in team_games.columns:
            match_rows = team_games.drop_duplicates(subset=["gameid"]).copy()
            total_games = len(match_rows)
            results = pd.to_numeric(match_rows["result"], errors="coerce").fillna(0).astype(int)
            wins = int((results == 1).sum())
            losses = max(0, total_games - wins)

            if "side" in match_rows.columns:
                sides = match_rows["side"].astype(str).str.strip().str.lower()
                blue_mask = sides == "blue"
                red_mask = sides == "red"
                blue_games = int(blue_mask.sum())
                blue_wins = int((results[blue_mask] == 1).sum())
                red_games = int(red_mask.sum())
                red_wins = int((results[red_mask] == 1).sum())

        winrate = round(wins / total_games, 4) if total_games > 0 else 0.0
        blue_winrate = round(blue_wins / blue_games, 4) if blue_games > 0 else 0.0
        red_winrate = round(red_wins / red_games, 4) if red_games > 0 else 0.0

        # Draft tendencies (Opponent Target Bans & Team Priority Picks)
        scoped_drafts = self._filter_scout_league(season_drafts, league)
        bans_against_team: list[TeamBanStatItem] = []
        priority_picks: list[TeamBanStatItem] = []
        if not scoped_drafts.empty and "teamname" in scoped_drafts.columns:
            team_drafts = scoped_drafts[scoped_drafts["teamname"].astype(str) == canonical_team]
            if not team_drafts.empty:
                priority_picks = self._aggregate_draft_champions(
                    team_drafts,
                    ["pick1", "pick2", "pick3", "pick4", "pick5"],
                    total_games=len(team_drafts),
                    limit=8,
                )
                if "gameid" in team_drafts.columns:
                    team_gids = set(team_drafts["gameid"].astype(str).tolist())
                    opp_drafts = scoped_drafts[
                        (scoped_drafts["gameid"].astype(str).isin(team_gids))
                        & (scoped_drafts["teamname"].astype(str) != canonical_team)
                    ]
                    if not opp_drafts.empty:
                        bans_against_team = self._aggregate_draft_champions(
                            opp_drafts,
                            ["ban1", "ban2", "ban3", "ban4", "ban5"],
                            total_games=len(opp_drafts),
                            limit=8,
                        )

        # Fallback team KPIs from drafts if games table was unavailable
        if total_games == 0 and not scoped_drafts.empty and "teamname" in scoped_drafts.columns:
            td = scoped_drafts[scoped_drafts["teamname"].astype(str) == canonical_team]
            if not td.empty:
                total_games = len(td)
                res = pd.to_numeric(td["result"], errors="coerce").fillna(0).astype(int)
                wins = int((res == 1).sum())
                losses = max(0, total_games - wins)
                winrate = round(wins / total_games, 4) if total_games > 0 else 0.0
                if "side" in td.columns:
                    sides = td["side"].astype(str).str.strip().str.lower()
                    bm = sides == "blue"
                    rm = sides == "red"
                    blue_games = int(bm.sum())
                    blue_wins = int((res[bm] == 1).sum())
                    red_games = int(rm.sum())
                    red_wins = int((res[rm] == 1).sum())
                    blue_winrate = round(blue_wins / blue_games, 4) if blue_games > 0 else 0.0
                    red_winrate = round(red_wins / red_games, 4) if red_games > 0 else 0.0

        # Roster & Player Champion Pools
        role_order = {"top": 0, "jng": 1, "mid": 2, "bot": 3, "sup": 4}
        role_labels = {"top": "TOP", "jng": "JG", "mid": "MID", "bot": "ADC", "sup": "SUP"}
        players: list[PlayerScoutItem] = []

        if not team_games.empty and "playername" in team_games.columns:
            valid_pg = team_games[team_games["playername"].notna()].copy()
            valid_pg["_player"] = valid_pg["playername"].astype(str).str.strip()
            valid_pg = valid_pg[(valid_pg["_player"] != "") & (valid_pg["_player"].str.lower() != "nan")]

            temp_players: list[tuple[int, int, str, PlayerScoutItem]] = []
            for pname, p_df in valid_pg.groupby("_player"):
                p_games = len(p_df)
                p_res = pd.to_numeric(p_df["result"], errors="coerce").fillna(0).astype(int)
                p_wins = int((p_res == 1).sum())
                p_losses = max(0, p_games - p_wins)
                p_wr = round(p_wins / p_games, 4) if p_games > 0 else 0.0
                k = float(pd.to_numeric(p_df.get("kills", 0), errors="coerce").fillna(0).sum())
                d = float(pd.to_numeric(p_df.get("deaths", 0), errors="coerce").fillna(0).sum())
                a = float(pd.to_numeric(p_df.get("assists", 0), errors="coerce").fillna(0).sum())
                p_kda = round((k + a) / max(1.0, d), 2)

                pos_raw = ""
                if "position" in p_df.columns and not p_df["position"].dropna().empty:
                    pos_raw = str(p_df["position"].dropna().astype(str).str.lower().mode().iloc[0]).strip()
                pos_display = role_labels.get(pos_raw, pos_raw.upper() if pos_raw else "FLEX")

                champ_pool: list[PlayerChampionPoolItem] = []
                if "champion" in p_df.columns:
                    for cname, c_df in p_df.groupby("champion"):
                        c_str = str(cname).strip()
                        if not c_str or c_str.lower() == "nan":
                            continue
                        cg = len(c_df)
                        cres = pd.to_numeric(c_df["result"], errors="coerce").fillna(0).astype(int)
                        cw = int((cres == 1).sum())
                        cl = max(0, cg - cw)
                        cwr = round(cw / cg, 4) if cg > 0 else 0.0
                        ck = float(pd.to_numeric(c_df.get("kills", 0), errors="coerce").fillna(0).sum())
                        cd = float(pd.to_numeric(c_df.get("deaths", 0), errors="coerce").fillna(0).sum())
                        ca = float(pd.to_numeric(c_df.get("assists", 0), errors="coerce").fillna(0).sum())
                        ckda = round((ck + ca) / max(1.0, cd), 2)
                        champ_pool.append(
                            PlayerChampionPoolItem(
                                champion=c_str,
                                icon_url=self.ddragon.get_icon_url(c_str),
                                games=cg,
                                wins=cw,
                                losses=cl,
                                winrate=cwr,
                                kda=ckda,
                            )
                        )
                champ_pool.sort(key=lambda item: (-item.games, -item.winrate, item.champion))

                temp_players.append(
                    (
                        role_order.get(pos_raw, 99),
                        -p_games,
                        str(pname),
                        PlayerScoutItem(
                            playername=str(pname),
                            position=pos_display,
                            games=p_games,
                            wins=p_wins,
                            losses=p_losses,
                            winrate=p_wr,
                            kda=p_kda,
                            champion_pool=champ_pool[:6],
                        ),
                    )
                )

            temp_players.sort(key=lambda x: (x[0], x[1], x[2]))
            players = [item[3] for item in temp_players]

        return TeamScoutResponse(
            team=canonical_team,
            season=season,
            league=league,
            leagues_played=leagues_played,
            total_games=total_games,
            wins=wins,
            losses=losses,
            winrate=winrate,
            blue_games=blue_games,
            blue_wins=blue_wins,
            blue_winrate=blue_winrate,
            red_games=red_games,
            red_wins=red_wins,
            red_winrate=red_winrate,
            bans_against_team=bans_against_team,
            priority_picks=priority_picks,
            players=players,
        )

    # ── Meta Leaderboard ─────────────────────────────────────────────────────
    def get_leaderboard(
        self,
        season: int = 16,
        patch: str = "All Patches",
        role: str = "ALL",
        search: str = "",
        limit: int = 60,
    ) -> LeaderboardResponse:
        season_pro = self._filter_season(self.pro_all, season)

        table_data = season_pro.copy()
        if not _is_all_patches(patch):
            target_patch = _safe_canonical_patch(patch)
            if target_patch is None:
                table_data = table_data.iloc[0:0]
            else:
                patch_col = table_data["_canon_patch"] if "_canon_patch" in table_data.columns else table_data["patch"].map(canonical_patch)
                table_data = table_data[patch_col == target_patch]

        table_data = StatsAnalyzer.collapse_stats(table_data)

        if role and role.strip().upper() != "ALL":
            norm_r = UI_TO_ROLE.get(role.strip().upper(), role.strip().lower())
            valid_role_champs = {c for c, roles in self.roles.items() if norm_r in roles}
            table_data = table_data[table_data["champion"].isin(valid_role_champs)]

        if search:
            table_data = table_data[
                table_data["champion"].str.contains(search, case=False, na=False, regex=False)
            ]

        rows = []
        if not table_data.empty:
            sorted_df = (
                table_data.sort_values(["presence", "games_played"], ascending=[False, False])
                .head(limit)
            )
            for _, r in sorted_df.iterrows():
                c = r["champion"]
                c_roles = [p.upper() for p in self.roles.get(c, ())]
                rows.append(
                    LeaderboardRow(
                        champion=c,
                        icon_url=self.ddragon.get_icon_url(c),
                        role=" / ".join(c_roles) or "—",
                        games_played=_safe_int(r.get("games_played"), 0),
                        wins=_safe_int(r.get("wins"), 0),
                        bans=_safe_int(r.get("bans"), 0),
                        presence=_safe_float(r.get("presence"), 0.0),
                        winrate=_safe_float(r.get("winrate"), 0.0),
                        kda=_safe_float(r.get("kda"), 0.0),
                        avg_gd15=_safe_float(r.get("avg_gd15"), 0.0),
                        avg_dpm=_safe_float(r.get("avg_dpm"), 0.0),
                    )
                )

        return LeaderboardResponse(
            season=season,
            patch=patch,
            role_filter=role,
            total_count=len(rows),
            rows=rows,
        )


app_state = AppState()
