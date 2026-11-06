"""In-memory Application State and Services for the FastAPI backend."""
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
    DraftPresetItem,
    DraftPresetsResponse,
)


class AppState:
    """Singleton holding in-memory datasets and analytical services."""

    def __init__(self):
        self.repo = StatsRepository()
        self.ddragon = DataDragonClient()
        self.pro_all: pd.DataFrame = pd.DataFrame()
        self.drafts: pd.DataFrame = pd.DataFrame()
        self.changes: pd.DataFrame = pd.DataFrame()
        self.roles: dict[str, tuple[str, ...]] = {}
        self.seasons: list[tuple[int, str]] = []
        self.patches_by_season: dict[int, list[str]] = {}
        self.all_champions: list[str] = []
        self._meta_cache: dict[tuple[int, str, str], RoleMetaResponse] = {}
        self._presets_cache: dict[int, DraftPresetsResponse] = {}

    def initialize(self) -> None:
        """Loads and pre-aggregates all datasets into memory on server boot."""
        self.pro_all = self.repo.load_pro_stats()
        self.drafts = self.repo.load_drafts()
        self.changes = self.repo.load_patch_changes()
        self.roles = self.repo.load_champion_roles()
        MLEngine.load_artifact()

        if not self.pro_all.empty:
            self.seasons = available_seasons(self.pro_all["patch"].dropna().unique())
            self.all_champions = sorted(self.pro_all["champion"].dropna().unique().tolist())
            for s_int, _ in self.seasons:
                s_patches = self.repo.get_season_patches(self.pro_all, s_int)
                self.patches_by_season[s_int] = ["All Patches"] + s_patches
        else:
            self.seasons = [(16, "Season 16 (2026)"), (15, "Season 15 (2025)")]
            self.patches_by_season = {16: ["All Patches"], 15: ["All Patches"]}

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
        cache_key = (season, league, patch)
        if cache_key in self._meta_cache:
            return self._meta_cache[cache_key]

        season_df = self.pro_all[self.pro_all["patch"].map(patch_season) == season].copy()
        if season_df.empty:
            season_df = self.pro_all.copy()

        meta_df = season_df.copy()
        if league != "All Major":
            meta_df = meta_df[meta_df["league"] == league]
        else:
            if patch != "All Patches":
                major_matches = meta_df[(meta_df["patch"].map(canonical_patch) == canonical_patch(patch)) & (meta_df["league"].isin(MAJOR_LEAGUES))]
                if not major_matches.empty:
                    meta_df = major_matches
            else:
                major_matches = meta_df[meta_df["league"].isin(MAJOR_LEAGUES)]
                if not major_matches.empty:
                    meta_df = major_matches

        raw_metas = StatsAnalyzer.generate_role_meta(meta_df, self.roles, patch=patch, min_champs=5)
        columns = []
        for rdata in raw_metas:
            champ_items = [
                RoleMetaItem(
                    rank=idx,
                    champion=c["champion"],
                    icon_url=self.ddragon.get_icon_url(c["champion"]),
                    presence=float(c.get("presence", 0.0)),
                    winrate=float(c.get("winrate", 0.0)),
                    games=int(c.get("games", 0)),
                    score=float(c.get("score", 0.0)),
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
        season_df = self.pro_all[self.pro_all["patch"].map(patch_season) == season].copy()
        if season_df.empty:
            season_df = self.pro_all.copy()

        meta_df = season_df.copy()
        if league != "All Major":
            meta_df = meta_df[meta_df["league"] == league]

        assigned_roles = self.roles.get(champion, ())
        primary_role = role or (assigned_roles[0].upper() if assigned_roles else "FLEX")

        bullets = ChampionExplainer.explain_meta_champion(
            champion,
            patch,
            None if league == "All Major" else league,
            meta_df,
            self.drafts,
            self.changes,
            self.roles,
        )

        tactical_drivers = [b for b in bullets if not b.startswith("Synergy with:")]
        synergy_profile = [b for b in bullets if b.startswith("Synergy with:")]

        # Query telemetry for KPI badges
        if patch == "All Patches":
            c_stats = meta_df[meta_df["champion"] == champion]
            if c_stats.empty:
                c_stats = season_df[season_df["champion"] == champion]
        else:
            c_stats = meta_df[(meta_df["champion"] == champion) & (meta_df["patch"].map(canonical_patch) == canonical_patch(patch))]
            if c_stats.empty:
                c_stats = season_df[(season_df["champion"] == champion) & (season_df["patch"].map(canonical_patch) == canonical_patch(patch))]
        if c_stats.empty:
            c_stats = season_df[season_df["champion"] == champion]

        if not c_stats.empty:
            c_coll = StatsAnalyzer.collapse_stats(c_stats)
            c_row = c_coll.iloc[0]
            pres_val = float(c_row.get("presence", 0.0) or 0.0)
            wr_val = float(c_row.get("winrate", 0.5) or 0.5)
            games_val = int(c_row.get("games_played", 0) or 0)
            gd15_val = float(c_row.get("avg_gd15", 0.0) or 0.0)
            dpm_val = float(c_row.get("avg_dpm", 0.0) or 0.0)
        else:
            pres_val, wr_val, games_val, gd15_val, dpm_val = 0.0, 0.5, 0, 0.0, 0.0

        # Patch notes
        patch_notes = []
        if not self.changes.empty:
            c_changes = self.changes[self.changes["champion"] == champion]
            if season:
                c_changes = c_changes[c_changes["patch"].map(patch_season) == season]
            for _, r in c_changes.head(4).iterrows():
                patch_notes.append(
                    PatchNoteItem(
                        patch=str(r["patch"]),
                        category=str(r["category"]),
                        detail=str(r["detail"]),
                    )
                )

        # Empirical lane counters
        counters = []
        c_counters = MLEngine.get_top_counters(champion, role=primary_role.lower() if primary_role else None, top_n=3)
        if not c_counters:
            c_counters = MLEngine.get_top_counters(champion, role=None, min_games=3, top_n=3)
        for cnt in c_counters:
            opp_name = cnt.get("opponent", cnt.get("champion", "Unknown"))
            g_cnt = int(cnt.get("games", 0))
            opp_wr = float(cnt.get("opponent_winrate", 0.5))
            w_cnt = int(cnt.get("wins", round(opp_wr * g_cnt)))
            l_cnt = int(cnt.get("losses", max(0, g_cnt - w_cnt)))
            counters.append(
                LaneCounterItem(
                    opponent=opp_name,
                    opponent_icon=self.ddragon.get_icon_url(opp_name),
                    role=str(cnt.get("role", primary_role)).upper(),
                    opponent_winrate=opp_wr,
                    opponent_gd15=float(cnt.get("opponent_gd15", 0.0)),
                    games=g_cnt,
                    wins=w_cnt,
                    losses=l_cnt,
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
                "gd15": gd15_val,
                "dpm": dpm_val,
                "presence": pres_val,
            },
            tactical_drivers=tactical_drivers,
            synergy_profile=synergy_profile,
            patch_notes=patch_notes,
            counters=counters,
        )

    # ── Live Draft Assistant ─────────────────────────────────────────────────
    def evaluate_draft(self, req: DraftEvaluateRequest) -> DraftEvaluateResponse:
        season_pro = self.pro_all[self.pro_all["patch"].map(patch_season) == req.season].copy()
        if season_pro.empty:
            season_pro = self.pro_all.copy()
        season_drafts = self.drafts[self.drafts["patch"].map(patch_season) == req.season].copy()
        if season_drafts.empty:
            season_drafts = self.drafts.copy()

        # Subset by patch
        if req.patch != "All Patches":
            st_df = season_pro[season_pro["patch"] == req.patch].copy()
            dr_df = season_drafts[season_drafts["patch"] == req.patch].copy()
            if st_df.empty:
                st_df = season_pro.copy()
            if dr_df.empty:
                dr_df = season_drafts.copy()
        else:
            st_df = season_pro.copy()
            dr_df = season_drafts.copy()

        # Subset by league
        if req.league != "All Major":
            st_sub = st_df[st_df["league"] == req.league]
            dr_sub = dr_df[dr_df["league"] == req.league]
            if not st_sub.empty:
                st_df = st_sub
            if not dr_sub.empty:
                dr_df = dr_sub
        else:
            major_st = st_df[st_df["league"].isin(MAJOR_LEAGUES)]
            if not major_st.empty:
                st_df = major_st
            major_dr = dr_df[dr_df["league"].isin(MAJOR_LEAGUES)]
            if not major_dr.empty:
                dr_df = major_dr
            st_df = StatsAnalyzer.collapse_stats(st_df)

        blue_dict = {f"ban{i}": req.blue.get(f"ban{i}") for i in range(1, 6)}
        blue_dict.update({f"pick{i}": req.blue.get(f"pick{i}") for i in range(1, 6)})
        red_dict = {f"ban{i}": req.red.get(f"ban{i}") for i in range(1, 6)}
        red_dict.update({f"pick{i}": req.red.get(f"pick{i}") for i in range(1, 6)})

        turn_info = DraftEngine.current_turn_info(req.first_side, blue_dict, red_dict)
        taken = {v for v in {**blue_dict, **red_dict}.values() if v}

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
                try:
                    why_reasons = ChampionExplainer.draft_recommendation_reasons(
                        c_name,
                        req.patch,
                        league_arg,
                        st_df,
                        dr_df,
                        self.changes,
                        self.roles,
                    )[:2]
                except Exception:
                    pass

                recommendations.append(
                    DraftRecommendationItem(
                        champion=c_name,
                        icon_url=self.ddragon.get_icon_url(c_name),
                        presence=float(presence_val),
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
    def get_draft_presets(self, season: int = 16) -> DraftPresetsResponse:
        """Returns historical tournament and regional matches with series game numbers and auto-role sorting."""
        if season in self._presets_cache:
            return self._presets_cache[season]

        if self.drafts.empty:
            return DraftPresetsResponse(season=season, presets=[])

        season_df = self.drafts[self.drafts["patch"].map(patch_season) == season].copy()
        if season_df.empty:
            season_df = self.drafts.copy()

        required_cols = [f"ban{i}" for i in range(1, 6)] + [f"pick{i}" for i in range(1, 6)]
        clean_df = season_df.dropna(subset=required_cols + ["teamname"]).copy()

        # Group games chronologically
        games: dict[str, dict[str, Any]] = {}
        ordered_gids = []
        for _, row in clean_df.iterrows():
            gid = str(row["gameid"])
            side = str(row["side"]).strip().capitalize()
            if gid not in games:
                games[gid] = {"Blue": None, "Red": None}
                ordered_gids.append(gid)
            games[gid][side] = row

        # Tournament categories
        def get_category(lg: str) -> str:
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

        # Track series game number per (league, patch, team pair)
        series_tracker: dict[tuple[str, str, frozenset[str]], int] = {}
        prev_series_key = None
        current_game_num = 0

        # Build list of candidate matches
        parsed_matches = []
        role_norm = {"top": "TOP", "jng": "JG", "mid": "MID", "bot": "ADC", "sup": "SUP"}

        for gid in ordered_gids:
            gdata = games[gid]
            b, r = gdata["Blue"], gdata["Red"]
            if b is None or r is None:
                continue

            b_team = str(b["teamname"]).strip()
            r_team = str(r["teamname"]).strip()
            lg = str(b["league"]).strip()
            pt = canonical_patch(str(b["patch"]))
            pair = frozenset([b_team, r_team])
            series_key = (lg, pt, pair)

            if series_key == prev_series_key:
                current_game_num += 1
            else:
                current_game_num = 1
            prev_series_key = series_key

            # Global set tracker if multiple series occur on same patch
            set_instance = series_tracker.get(series_key, 0)
            if current_game_num == 1:
                set_instance += 1
                series_tracker[series_key] = set_instance

            set_prefix = f"Set {set_instance} " if set_instance > 1 else ""
            game_label = f"[{lg} {pt}] {b_team} vs {r_team} — {set_prefix}Game {current_game_num}"

            # Auto-assign 5 picks to optimal [TOP, JG, MID, ADC, SUP] roles
            b_raw_picks = [str(b[f"pick{i}"]) for i in range(1, 6)]
            r_raw_picks = [str(r[f"pick{i}"]) for i in range(1, 6)]

            b_assigned = DraftEngine.assign_team_roles(b_raw_picks, self.roles)
            r_assigned = DraftEngine.assign_team_roles(r_raw_picks, self.roles)

            # Map into slot order: pick1=TOP, pick2=JG, pick3=MID, pick4=ADC, pick5=SUP
            b_sorted_picks = [c for _, c in b_assigned]
            r_sorted_picks = [c for _, c in r_assigned]

            blue_slots = {f"ban{i}": str(b[f"ban{i}"]) for i in range(1, 6)}
            for i, c in enumerate(b_sorted_picks, 1):
                blue_slots[f"pick{i}"] = c

            red_slots = {f"ban{i}": str(r[f"ban{i}"]) for i in range(1, 6)}
            for i, c in enumerate(r_sorted_picks, 1):
                red_slots[f"pick{i}"] = c

            winner = "Blue" if int(b.get("result", 0)) == 1 else "Red"
            first_side = "Red" if str(r.get("firstPick")) in ("1", "1.0", "True") else "Blue"
            cat = get_category(lg)

            parsed_matches.append(
                DraftPresetItem(
                    game_id=gid,
                    label=game_label,
                    season=season,
                    league=lg,
                    tournament_category=cat,
                    patch=pt,
                    game_number=current_game_num,
                    blue_team=b_team,
                    red_team=r_team,
                    first_side=first_side,
                    winner=winner,
                    blue=blue_slots,
                    red=red_slots,
                    blue_roles=["TOP", "JG", "MID", "ADC", "SUP"],
                    red_roles=["TOP", "JG", "MID", "ADC", "SUP"],
                )
            )

        # Priority scoring for marquee order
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

        def match_sort_key(m: DraftPresetItem):
            base_prio = prio_map.get(m.tournament_category, 10)
            team_bonus = 20 if (m.blue_team in marquee_teams and m.red_team in marquee_teams) else (10 if (m.blue_team in marquee_teams or m.red_team in marquee_teams) else 0)
            p_sort = patch_sort_key(m.patch)
            return (base_prio + team_bonus, p_sort, -m.game_number)

        parsed_matches.sort(key=match_sort_key, reverse=True)

        # Collect distinct leagues present
        distinct_leagues = sorted(list({m.league for m in parsed_matches}))
        res = DraftPresetsResponse(
            season=season,
            leagues=distinct_leagues,
            presets=parsed_matches,
        )
        self._presets_cache[season] = res
        return res

    # ── Scouting Console ─────────────────────────────────────────────────────
    def get_scout_detail(self, champion: str, season: int = 16) -> ChampionScoutResponse:
        season_pro = self.pro_all[self.pro_all["patch"].map(patch_season) == season].copy()
        if season_pro.empty:
            season_pro = self.pro_all.copy()

        champ_data = season_pro[season_pro["champion"] == champion]
        if not champ_data.empty:
            c_coll = StatsAnalyzer.collapse_stats(champ_data)
            c_row = c_coll.iloc[0]
            total_games = int(c_row.get("games_played", 0) or 0)
            pro_wr = float(c_row.get("winrate", 0.5) or 0.5)
            avg_gd15 = float(c_row.get("avg_gd15", 0.0) or 0.0)
            avg_dpm = float(c_row.get("avg_dpm", 0.0) or 0.0)
            peak_presence = float(champ_data["presence"].max() if "presence" in champ_data.columns else 0.0)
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
                ratings.append(RatingAxisItem(axis=a_key, label=a_lbl, score=int(prof.get(a_key, 5))))

        # Top counters
        top_counters = []
        for c in MLEngine.get_top_counters(champion, top_n=3):
            g_cnt = int(c.get("games", 0))
            opp_wr = float(c.get("opponent_winrate", 0.5))
            w_cnt = int(c.get("wins", round(opp_wr * g_cnt)))
            l_cnt = int(c.get("losses", max(0, g_cnt - w_cnt)))
            top_counters.append(
                LaneCounterItem(
                    opponent=c["opponent"],
                    opponent_icon=self.ddragon.get_icon_url(c["opponent"]),
                    role=c["role"].upper(),
                    opponent_winrate=opp_wr,
                    opponent_gd15=float(c.get("opponent_gd15", 0.0)),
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
                    winrate=float(s["winrate"]),
                    wr_lift=float(s["wr_lift"]),
                    games=int(s["games"]),
                )
            )

        # Patch notes
        patch_notes = []
        if not self.changes.empty:
            c_changes = self.changes[self.changes["champion"] == champion]
            if season:
                c_changes = c_changes[c_changes["patch"].map(patch_season) == season]
            for _, r in c_changes.head(4).iterrows():
                patch_notes.append(
                    PatchNoteItem(
                        patch=str(r["patch"]),
                        category=str(r["category"]),
                        detail=str(r["detail"]),
                    )
                )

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
                        winrate=float(row["winrate"]),
                        presence=float(row["presence"]),
                        games_played=int(row["games_played"]),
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

    # ── Meta Leaderboard ─────────────────────────────────────────────────────
    def get_leaderboard(
        self,
        season: int = 16,
        patch: str = "All",
        role: str = "ALL",
        search: str = "",
        limit: int = 60,
    ) -> LeaderboardResponse:
        season_pro = self.pro_all[self.pro_all["patch"].map(patch_season) == season].copy()
        if season_pro.empty:
            season_pro = self.pro_all.copy()

        table_data = season_pro.copy()
        if patch != "All":
            filtered_tbl = table_data[table_data["patch"].map(canonical_patch) == canonical_patch(patch)]
            if not filtered_tbl.empty:
                table_data = filtered_tbl

        table_data = StatsAnalyzer.collapse_stats(table_data)

        if role != "ALL":
            norm_r = UI_TO_ROLE.get(role, role.lower())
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
                        games_played=int(r.get("games_played", 0) or 0),
                        wins=int(r.get("wins", 0) or 0),
                        bans=int(r.get("bans", 0) or 0),
                        presence=float(r.get("presence", 0.0) or 0.0),
                        winrate=float(r.get("winrate", 0.0) or 0.0),
                        kda=float(r.get("kda", 0.0) or 0.0),
                        avg_gd15=float(r.get("avg_gd15", 0.0) or 0.0),
                        avg_dpm=float(r.get("avg_dpm", 0.0) or 0.0),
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
