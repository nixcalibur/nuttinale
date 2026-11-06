"""View component for Current META by Role overview and interactive explanation drawer."""
import pandas as pd
import streamlit as st

from core.patches import canonical_patch, patch_sort_key, patch_season, available_seasons
from core.stats import StatsAnalyzer
from core.explainer import ChampionExplainer
from core.ml_engine import MLEngine
from data.repository import MAJOR_LEAGUES, StatsRepository
from data.ddragon import DataDragonClient
from views.components import UIComponents


class RoleMetaView:
    """Renders the top-of-page Current META by Role overview and click-to-explain drawer."""

    def __init__(self, repo: StatsRepository, ddragon: DataDragonClient):
        self.repo = repo
        self.ddragon = ddragon

    def _get_season_patches(self, pro_df: pd.DataFrame, season_int: int | None = None) -> list[str]:
        fn = getattr(self.repo, "get_season_patches", None)
        if callable(fn):
            return fn(pro_df, season_int)
        try:
            from data.repository import StatsRepository
            fresh_repo = StatsRepository()
            fn_fresh = getattr(fresh_repo, "get_season_patches", None)
            if callable(fn_fresh):
                return fn_fresh(pro_df, season_int)
        except Exception:
            pass
        subset = pro_df if season_int is None else pro_df[pro_df["patch"].map(patch_season) == season_int]
        return sorted(subset["patch"].dropna().map(canonical_patch).unique(), key=patch_sort_key, reverse=True)

    @st.fragment
    def render(self, pro_all: pd.DataFrame, show_local_filters: bool = True) -> None:
        st.markdown('<div id="current-meta" class="meta-section-anchor"></div>', unsafe_allow_html=True)
        champ_roles = self.repo.load_champion_roles()

        avail_seasons = available_seasons(pro_all["patch"].dropna().unique())
        season_labels = [s[1] for s in avail_seasons] if avail_seasons else ["All Seasons"]

        st.session_state.setdefault("meta_why_champ", None)
        st.session_state.setdefault("meta_why_role", None)
        st.session_state.setdefault("meta_inspect_champ_dropdown", "— Search / Inspect —")
        if "meta_season" not in st.session_state and season_labels:
            st.session_state["meta_season"] = season_labels[0]
        if "meta_league" not in st.session_state:
            st.session_state["meta_league"] = "All Major"

        all_champs_sorted = sorted(pro_all["champion"].dropna().unique().tolist())
        inspect_options = ["— Search / Inspect —"] + all_champs_sorted

        # Resolve selected season dataframe and patches
        curr_season_label = st.session_state.get("meta_season", season_labels[0] if season_labels else "")
        sel_season_int = next((s[0] for s in avail_seasons if s[1] == curr_season_label), None)
        if sel_season_int is not None:
            season_df = pro_all[pro_all["patch"].map(patch_season) == sel_season_int].copy()
        else:
            season_df = pro_all.copy()

        season_patches = self._get_season_patches(pro_all, sel_season_int)
        patch_choices = ["All Patches"] + season_patches

        def _on_season_change() -> None:
            st.session_state.meta_why_champ = None
            st.session_state.meta_why_role = None
            st.session_state["meta_inspect_champ_dropdown"] = "— Search / Inspect —"
            new_s_label = st.session_state.get("meta_season")
            new_s_int = next((s[0] for s in avail_seasons if s[1] == new_s_label), None)
            new_patches = self._get_season_patches(pro_all, new_s_int)
            st.session_state["meta_patch"] = new_patches[0] if new_patches else "All Patches"

        def _on_filter_change() -> None:
            st.session_state.meta_why_champ = None
            st.session_state.meta_why_role = None
            st.session_state["meta_inspect_champ_dropdown"] = "— Search / Inspect —"

        def _on_inspect_change() -> None:
            sel = st.session_state.get("meta_inspect_champ_dropdown")
            if sel and sel != "— Search / Inspect —":
                st.session_state.meta_why_champ = sel
                r = champ_roles.get(sel, "Meta")
                st.session_state.meta_why_role = r[0] if isinstance(r, (tuple, list)) and r else (r if isinstance(r, str) else "Meta")
            else:
                st.session_state.meta_why_champ = None
                st.session_state.meta_why_role = None

        def _on_champ_click(c_name: str, r_label: str) -> None:
            st.session_state.meta_why_champ = c_name
            st.session_state.meta_why_role = r_label
            st.session_state["meta_inspect_champ_dropdown"] = c_name

        def _on_close_click() -> None:
            st.session_state.meta_why_champ = None
            st.session_state.meta_why_role = None
            st.session_state["meta_inspect_champ_dropdown"] = "— Search / Inspect —"

        def _on_scout_click(c_name: str) -> None:
            st.session_state["scout_champ_select"] = c_name
            st.session_state.meta_why_champ = None
            st.session_state.meta_why_role = None
            st.session_state["meta_inspect_champ_dropdown"] = "— Search / Inspect —"

        # Synchronize selectbox pre-widget state with meta_why_champ and meta_patch
        curr_champ = st.session_state.get("meta_why_champ")
        if curr_champ and curr_champ in inspect_options:
            st.session_state["meta_inspect_champ_dropdown"] = curr_champ
        elif st.session_state.get("meta_inspect_champ_dropdown") not in inspect_options:
            st.session_state["meta_inspect_champ_dropdown"] = "— Search / Inspect —"

        curr_patch = st.session_state.get("meta_patch")
        if curr_patch not in patch_choices:
            st.session_state["meta_patch"] = season_patches[0] if season_patches else "All Patches"

        if show_local_filters:
            meta_col1, meta_col_season, meta_col_league, meta_col_patch, meta_col_inspect = st.columns(
                [1.8, 1.25, 0.95, 1.05, 1.45], vertical_alignment="bottom"
            )
            with meta_col1:
                st.markdown(
                    '<div class="meta-section-header">'
                    '<h2 class="meta-main-title">Current Role Meta</h2>'
                    '<p class="meta-main-desc">Competitive staples ranked by presence and win rate across major regions.</p>'
                    '</div>',
                    unsafe_allow_html=True,
                )
            with meta_col_season:
                meta_season = st.selectbox(
                    "Season",
                    season_labels,
                    key="meta_season",
                    on_change=_on_season_change,
                )
            with meta_col_league:
                meta_league = st.selectbox(
                    "League",
                    ["All Major"] + MAJOR_LEAGUES,
                    key="meta_league",
                    on_change=_on_filter_change,
                )
            with meta_col_patch:
                meta_patch = st.selectbox(
                    "Patch",
                    patch_choices,
                    key="meta_patch",
                    on_change=_on_filter_change,
                )
            with meta_col_inspect:
                st.selectbox(
                    "Inspect Champion",
                    inspect_options,
                    key="meta_inspect_champ_dropdown",
                    on_change=_on_inspect_change,
                )
        else:
            meta_season = st.session_state.get("meta_season", season_labels[0] if season_labels else "")
            meta_league = st.session_state.get("meta_league", "All Major")
            meta_patch = st.session_state.get("meta_patch", patch_choices[0] if patch_choices else "All Patches")

            meta_col1, meta_col_inspect = st.columns([3.5, 1.5], vertical_alignment="bottom")
            with meta_col1:
                st.markdown(
                    '<div class="meta-section-header">'
                    '<h2 class="meta-main-title">Current Role Meta</h2>'
                    '<p class="meta-main-desc">Competitive staples ranked by presence and win rate across major regions.</p>'
                    '</div>',
                    unsafe_allow_html=True,
                )
            with meta_col_inspect:
                st.selectbox(
                    "Inspect Champion",
                    inspect_options,
                    key="meta_inspect_champ_dropdown",
                    on_change=_on_inspect_change,
                )

        meta_df = season_df.copy()
        if meta_league != "All Major":
            meta_df = meta_df[meta_df["league"] == meta_league]
        else:
            if meta_patch != "All Patches":
                major_matches = meta_df[(meta_df["patch"].map(canonical_patch) == canonical_patch(meta_patch)) & (meta_df["league"].isin(MAJOR_LEAGUES))]
                if not major_matches.empty:
                    meta_df = meta_df[meta_df["league"].isin(MAJOR_LEAGUES)]
            else:
                major_matches = meta_df[meta_df["league"].isin(MAJOR_LEAGUES)]
                if not major_matches.empty:
                    meta_df = major_matches

        role_metas = StatsAnalyzer.generate_role_meta(meta_df, champ_roles, patch=meta_patch, min_champs=5)

        if role_metas:
            st.markdown('<div class="meta-grid-spacer"></div>', unsafe_allow_html=True)

            def _render_role_card(col, rdata: dict) -> None:
                with col, st.container(border=True):
                    st.markdown(
                        f'<div class="meta-role-header">'
                        f'<div class="meta-role-title-group">'
                        f'<span class="meta-role-title">{rdata["label"]}</span>'
                        f'<span class="meta-role-subtitle">Top {len(rdata["champions"])} Picks</span>'
                        f'</div>'
                        f'<div class="meta-col-legend">'
                        f'<span>Presence / Win</span>'
                        f'</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                    for idx, cinfo in enumerate(rdata["champions"], 1):
                        champ_name = cinfo["champion"]
                        c_url = self.ddragon.get_icon_url(champ_name)
                        r_ico, r_name, r_stat = st.columns([0.85, 2.15, 1.60], vertical_alignment="center", gap="small")
                        with r_ico:
                            st.markdown(UIComponents.brief_rank_icon_html(idx, c_url, size=46), unsafe_allow_html=True)
                        with r_name:
                            st.button(
                                champ_name,
                                key=f"meta_btn_{rdata['role_key']}_{champ_name}_{idx}",
                                type="tertiary",
                                width="stretch",
                                on_click=_on_champ_click,
                                args=(champ_name, rdata["label"]),
                            )
                        with r_stat:
                            st.markdown(UIComponents.render_meta_stat_pills_html(cinfo["presence"], cinfo["winrate"]), unsafe_allow_html=True)

            top_row = role_metas[:3]
            bot_row = role_metas[3:]

            top_cols = st.columns(len(top_row), gap="medium")
            for col, rdata in zip(top_cols, top_row):
                _render_role_card(col, rdata)

            if bot_row:
                st.markdown('<div class="meta-row-divider"></div>', unsafe_allow_html=True)
                if len(bot_row) == 2:
                    bot_outer = st.columns([0.48, 1.02, 1.02, 0.48], gap="medium")
                    bot_cols = [bot_outer[1], bot_outer[2]]
                else:
                    bot_cols = st.columns(len(bot_row), gap="medium")
                for col, rdata in zip(bot_cols, bot_row):
                    _render_role_card(col, rdata)

            meta_why_champ = st.session_state.get("meta_why_champ")
            if meta_why_champ:
                patch = meta_patch
                league = None if meta_league == "All Major" else meta_league
                drafts = self.repo.load_drafts()
                changes = self.repo.load_patch_changes()
                role_raw = st.session_state.get("meta_why_role", "Meta")
                role_label = role_raw[0] if isinstance(role_raw, (tuple, list)) and role_raw else (str(role_raw) if role_raw else "Meta")

                combined_bullets = ChampionExplainer.explain_meta_champion(
                    meta_why_champ, patch, league, meta_df, drafts, changes, champ_roles
                )

                # Query telemetry for KPI badges
                if meta_patch == "All Patches":
                    c_stats = meta_df[meta_df["champion"] == meta_why_champ]
                    if c_stats.empty:
                        c_stats = season_df[season_df["champion"] == meta_why_champ]
                else:
                    c_stats = meta_df[(meta_df["champion"] == meta_why_champ) & (meta_df["patch"].map(canonical_patch) == canonical_patch(meta_patch))]
                    if c_stats.empty:
                        c_stats = pro_all[(pro_all["champion"] == meta_why_champ) & (pro_all["patch"].map(canonical_patch) == canonical_patch(meta_patch))]
                if c_stats.empty:
                    c_stats = pro_all[pro_all["champion"] == meta_why_champ]

                if not c_stats.empty:
                    c_collapsed = StatsAnalyzer.collapse_stats(c_stats)
                    c_row = c_collapsed.iloc[0]
                    pres_val = float(c_row.get("presence", 0.0) or 0.0)
                    wr_val = float(c_row.get("winrate", 0.5) or 0.5)
                    games_val = int(c_row.get("games_played", 0) or 0)
                    gd15_val = float(c_row.get("avg_gd15", 0.0) or 0.0)
                    dpm_val = float(c_row.get("avg_dpm", 0.0) or 0.0)
                else:
                    pres_val, wr_val, games_val, gd15_val, dpm_val = 0.0, 0.5, 0, 0.0, 0.0

                kpi_metrics = [
                    ("Presence", f"{pres_val:.0%}", "#7aa2f7"),
                    ("Win Rate", f"{wr_val:.1%}", "#10b981" if wr_val >= 0.5 else "#f43f5e"),
                    ("GD@15", f"{gd15_val:+.0f}", "#10b981" if gd15_val >= 0 else "#f43f5e"),
                    ("Avg DPM", f"{dpm_val:.0f}", "#e2e8f0"),
                    ("Games", f"{games_val:,}", "#94a3b8"),
                ]

                with st.container(border=True):
                    head_col, btn_col = st.columns([5, 1], vertical_alignment="center")
                    with head_col:
                        st.markdown(
                            UIComponents.champion_header_with_role_html(
                                meta_why_champ,
                                self.ddragon.get_icon_url(meta_why_champ),
                                champ_roles.get(meta_why_champ),
                                size=48,
                            ),
                            unsafe_allow_html=True,
                        )
                    with btn_col:
                        st.button("Close Drawer", key="close_meta_why_champ", type="secondary", on_click=_on_close_click, width="stretch")

                    meta_patch_desc = "Full Season" if meta_patch == "All Patches" else f"Patch {meta_patch}"
                    st.markdown(
                        f'<div class="meta-drawer-context-bar">'
                        f'<span class="meta-context-label">Meta Context</span>'
                        f'<span class="meta-context-pill">{meta_season}</span>'
                        f'<span class="meta-context-pill">{meta_league}</span>'
                        f'<span class="meta-context-pill">{meta_patch_desc}</span>'
                        f'<span class="meta-context-pill priority">{role_label} Priority</span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                    st.markdown(UIComponents.render_kpi_strip_html(kpi_metrics), unsafe_allow_html=True)

                    col_left, col_right = st.columns([1.3, 1.0], gap="large")
                    with col_left:
                        st.markdown('<div class="meta-drawer-subhead">Tactical Driver and Synergy Profile</div>', unsafe_allow_html=True)
                        if not combined_bullets:
                            st.markdown('<div class="why-meta-bullet-card">Dominant competitive presence and high draft priority across tournament series.</div>', unsafe_allow_html=True)
                        else:
                            bullet_cards = "".join([f'<div class="why-meta-bullet-card">{b}</div>' for b in combined_bullets])
                            st.markdown(bullet_cards, unsafe_allow_html=True)

                    with col_right:
                        st.markdown('<div class="meta-drawer-subhead">Patch Notes and Direct Counters</div>', unsafe_allow_html=True)
                        if changes is not None and not changes.empty:
                            c_changes = changes[changes["champion"] == meta_why_champ]
                            if not c_changes.empty:
                                recent_ch = c_changes.head(2)
                                ch_htmls = []
                                for _, ch_row in recent_ch.iterrows():
                                    b_badge = UIComponents.balance_badge_html(str(ch_row.get("category", "change")))
                                    ch_htmls.append(
                                        f'<div class="meta-patch-row">{b_badge} <strong>Patch {ch_row.get("patch")}</strong>: {ch_row.get("detail")}</div>'
                                    )
                                st.markdown(f'<div class="meta-patch-changes-list">{"".join(ch_htmls)}</div>', unsafe_allow_html=True)
                            else:
                                st.markdown('<div class="meta-neutral-note">No recent direct balance adjustments.</div>', unsafe_allow_html=True)
                        else:
                            st.markdown('<div class="meta-neutral-note">No patch change records available.</div>', unsafe_allow_html=True)

                        top_counters = MLEngine.get_top_counters(meta_why_champ, role=role_label, top_n=3)
                        if top_counters:
                            st.markdown('<div class="meta-drawer-subhead-mini">Hardest Lane Matchups</div>', unsafe_allow_html=True)
                            counter_rows = []
                            for cnt in top_counters:
                                opp = cnt.get("opponent", cnt.get("champion", "Unknown"))
                                opp_url = self.ddragon.get_icon_url(opp)
                                opp_wr = cnt.get("opponent_winrate", 0.5)
                                gd = cnt.get("opponent_gd15", 0)
                                gd_sign = "+" if gd > 0 else ""
                                counter_rows.append(
                                    f'<div class="meta-counter-row">'
                                    f'<img src="{opp_url}" class="meta-counter-icon" alt="{opp}" />'
                                    f'<span class="meta-counter-name">{opp}</span>'
                                    f'<span class="meta-counter-stat">{opp_wr:.0%} WR ({gd_sign}{gd:.0f} GD15)</span>'
                                    f'</div>'
                                )
                            st.markdown(f'<div class="meta-counters-container">{"".join(counter_rows)}</div>', unsafe_allow_html=True)

                        st.button(
                            f"Open {meta_why_champ} in Champion Scout",
                            key="scout_from_meta_why",
                            type="primary",
                            width="stretch",
                            on_click=_on_scout_click,
                            args=(meta_why_champ,),
                        )
        st.markdown('<div class="meta-section-footer"></div>', unsafe_allow_html=True)
