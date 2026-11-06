"""View component for analytical tabs: Champion Scouting & Matchup Intelligence and Meta Leaderboard."""
from html import escape
import pandas as pd
import plotly.express as px
import streamlit as st

from core.patches import canonical_patch, patch_sort_key, available_seasons, patch_season
from core.stats import StatsAnalyzer
from core.ml_engine import MLEngine, UI_TO_ROLE
from data.repository import StatsRepository
from data.ddragon import DataDragonClient
from views.components import UIComponents


class AnalyticsTabsView:
    """Renders Champion Scouting & Matchup Intelligence and the Meta Leaderboard."""

    def __init__(self, repo: StatsRepository, ddragon: DataDragonClient, champion_colors: dict[str, str]):
        self.repo = repo
        self.ddragon = ddragon
        self.champion_colors = champion_colors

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

    @staticmethod
    def _style_plotly_chart(fig) -> None:
        """Applies consistent dark-themed minimal layout to Plotly figures."""
        fig.update_layout(
            margin=dict(l=10, r=10, t=20, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#94a3b8", size=11),
            xaxis=dict(gridcolor="#1e243d", showline=False),
            yaxis=dict(gridcolor="#1e243d", showline=False),
        )

    def _render_counter_card_html(self, opponent: str, role: str, opp_wr: float, opp_gd15: float, games: int) -> str:
        opp_icon = self.ddragon.get_icon_url(opponent)
        gd_str = f"+{opp_gd15:.0f}" if opp_gd15 > 0 else f"{opp_gd15:.0f}"
        return (
            f'<div class="scout-matchup-card">'
            f'<div class="scout-matchup-champ">'
            f'<img src="{opp_icon}" class="scout-matchup-icon" alt="{escape(opponent)}" />'
            f'<div>'
            f'<div class="scout-matchup-name">{escape(opponent)}</div>'
            f'<div style="font-size: 0.68rem; color: #64748b; text-transform: uppercase;">{escape(role.upper())} &bull; {games} games</div>'
            f'</div>'
            f'</div>'
            f'<div class="scout-matchup-stat">'
            f'<span class="scout-matchup-badge neg">{opp_wr:.0%} Win</span>'
            f'<span style="font-size: 0.72rem; color: #f43f5e; font-weight: 700;">{gd_str} GD15</span>'
            f'</div>'
            f'</div>'
        )

    def _render_synergy_card_html(self, teammate: str, wr: float, wr_lift: float, games: int) -> str:
        tm_icon = self.ddragon.get_icon_url(teammate)
        lift_str = f"+{wr_lift:.1%}" if wr_lift > 0 else f"{wr_lift:.1%}"
        badge_cls = "pos" if wr_lift >= 0 else "neutral"
        return (
            f'<div class="scout-matchup-card">'
            f'<div class="scout-matchup-champ">'
            f'<img src="{tm_icon}" class="scout-matchup-icon" alt="{escape(teammate)}" />'
            f'<div>'
            f'<div class="scout-matchup-name">{escape(teammate)}</div>'
            f'<div style="font-size: 0.68rem; color: #64748b;">{games} games together</div>'
            f'</div>'
            f'</div>'
            f'<div class="scout-matchup-stat">'
            f'<span class="scout-matchup-badge {badge_cls}">{lift_str} Lift</span>'
            f'<span style="font-size: 0.72rem; color: #10b981; font-weight: 700;">{wr:.0%} WR</span>'
            f'</div>'
            f'</div>'
        )

    @st.fragment
    def render(self, pro_all: pd.DataFrame) -> None:
        st.markdown("---")
        tab_scout, tab_leaderboard = st.tabs(
            ["Champion Scouting & Matchups", "Meta Leaderboard"],
            on_change="rerun",
        )

        champ_roles = self.repo.load_champion_roles()
        avail_seasons = available_seasons(pro_all["patch"].dropna().unique()) if not pro_all.empty else []
        season_labels = [s[1] for s in avail_seasons]

        # ════════════════════════════════════════════════════════════════════
        #  TAB 1 — Champion Scouting & Matchup Intelligence
        # ════════════════════════════════════════════════════════════════════
        with tab_scout:
            if not tab_scout.open:
                pass
            elif pro_all.empty:
                st.info("No data yet — run `python -m ingestion.load_pro_stats` first.")
            else:
                all_champs = sorted(pro_all["champion"].dropna().unique().tolist())
                meta_champ = st.session_state.get("meta_why_champ")
                if meta_champ and meta_champ in all_champs and st.session_state.get("last_synced_meta_champ") != meta_champ:
                    st.session_state["scout_champ_select"] = meta_champ
                    st.session_state["last_synced_meta_champ"] = meta_champ

                default_scout = st.session_state.get("scout_champ_select") or meta_champ or "Aatrox"
                default_idx = all_champs.index(default_scout) if default_scout in all_champs else 0

                season_scout_options = season_labels + ["All Seasons"] if season_labels else ["All Seasons"]
                c_sel, c_season = st.columns([2.5, 2.0])
                with c_sel:
                    sel_champ = st.selectbox(
                        "Scout Champion",
                        all_champs,
                        index=default_idx,
                        key="scout_champ_select",
                    )
                with c_season:
                    sel_scout_season = st.selectbox(
                        "Season Filter",
                        season_scout_options,
                        index=0,
                        key="scout_season_select",
                    )

                sel_scout_int = next((s[0] for s in avail_seasons if s[1] == sel_scout_season), None)

                # Hero Header
                champ_icon_url = self.ddragon.get_icon_url(sel_champ)
                assigned_roles = champ_roles.get(sel_champ, ())
                roles_str = " / ".join(r.upper() for r in assigned_roles) if assigned_roles else "FLEX"
                season_badge = f'<span style="background: rgba(200, 155, 60, 0.15); color: #f1c40f; border: 1px solid rgba(200, 155, 60, 0.35); border-radius: 4px; padding: 2px 8px; font-size: 0.75rem; font-weight: 700; margin-left: 8px;">{escape(sel_scout_season)}</span>'

                st.markdown(
                    f'<div class="scout-hero-header">'
                    f'<img src="{champ_icon_url}" class="scout-hero-avatar" alt="{escape(sel_champ)}" />'
                    f'<div class="scout-hero-info">'
                    f'<div class="scout-hero-name">{escape(sel_champ)} {season_badge}</div>'
                    f'<div class="scout-hero-meta">'
                    f'<span style="color: #c89b3c; font-weight: 800;">{roles_str}</span> &bull; '
                    f'<span>Empirical Pro Telemetry & Matchup Model</span>'
                    f'</div>'
                    f'</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

                # Telemetry KPI Strip
                champ_data = pro_all[pro_all["champion"] == sel_champ]
                if sel_scout_int is not None:
                    champ_data = champ_data[champ_data["patch"].map(patch_season) == sel_scout_int]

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

                kpi_items = [
                    ("Total Games", f"{total_games:,}", "#f8fafc"),
                    ("Pro Win Rate", f"{pro_wr:.1%}", "#10b981" if pro_wr >= 0.5 else "#f43f5e"),
                    ("Avg GD@15", f"{avg_gd15:+.0f}", "#10b981" if avg_gd15 >= 0 else "#f43f5e"),
                    ("Avg DPM", f"{avg_dpm:.0f}", "#38bdf8"),
                    ("Peak Presence", f"{peak_presence:.0%}", "#c89b3c"),
                ]
                st.markdown(UIComponents.render_kpi_strip_html(kpi_items), unsafe_allow_html=True)

                # Two-column layout: 10-Axis Ratings & Empirical Matchups
                col_left, col_right = st.columns([1, 1], gap="medium")

                with col_left:
                    with st.container(border=True):
                        st.markdown(
                            '<div class="scout-card-title">'
                            '<span>10-Axis Empirical Ratings (1-10)</span>'
                            '</div>',
                            unsafe_allow_html=True,
                        )
                        prof = MLEngine.get_empirical_profile(sel_champ)
                        if prof:
                            ratings = [
                                ("laning", "Laning Prowess", int(prof.get("laning", 5))),
                                ("teamfight", "Teamfight Impact", int(prof.get("teamfight", 5))),
                                ("waveclear", "Waveclear / Macro", int(prof.get("waveclear", 5))),
                                ("scaling", "Late-Game Scaling", int(prof.get("scaling", 5))),
                                ("burst", "Burst Damage", int(prof.get("burst", 5))),
                                ("dps", "Sustained DPS", int(prof.get("dps", 5))),
                                ("tankiness", "Survivability", int(prof.get("tankiness", 5))),
                                ("engage", "Hard CC / Engage", int(prof.get("engage", 5))),
                                ("pick_potential", "Pick Threat", int(prof.get("pick_potential", 5))),
                                ("mobility", "Mobility / Safety", int(prof.get("mobility", 5))),
                            ]
                            st.markdown(UIComponents.render_ratings_bars_html(ratings), unsafe_allow_html=True)
                        else:
                            st.caption("No empirical rating vector available for this champion.")

                with col_right:
                    with st.container(border=True):
                        st.markdown(
                            '<div class="scout-card-title">'
                            '<span>Hardest Pro Lane Counters</span>'
                            '</div>',
                            unsafe_allow_html=True,
                        )
                        counters = MLEngine.get_top_counters(sel_champ, top_n=3)
                        if counters:
                            counter_cards = [
                                self._render_counter_card_html(
                                    c["opponent"], c["role"], c["opponent_winrate"], c["opponent_gd15"], c["games"]
                                )
                                for c in counters
                            ]
                            st.markdown(f'<div class="scout-matchup-list">{"".join(counter_cards)}</div>', unsafe_allow_html=True)
                        else:
                            st.caption("No empirical lane counter data recorded in pro matches.")

                        st.markdown('<div style="height: 14px;"></div>', unsafe_allow_html=True)
                        st.markdown(
                            '<div class="scout-card-title">'
                            '<span>Top Teammate Synergies</span>'
                            '</div>',
                            unsafe_allow_html=True,
                        )
                        synergies = MLEngine.get_top_synergies(sel_champ, top_n=3)
                        if synergies:
                            synergy_cards = [
                                self._render_synergy_card_html(
                                    s["teammate"], s["winrate"], s["wr_lift"], s["games"]
                                )
                                for s in synergies
                            ]
                            st.markdown(f'<div class="scout-matchup-list">{"".join(synergy_cards)}</div>', unsafe_allow_html=True)
                        else:
                            st.caption("No high-sample duo synergies recorded in pro matches.")

                # Lower section: Patch Notes & Patch Trendline
                st.markdown('<div style="height: 12px;"></div>', unsafe_allow_html=True)
                col_notes, col_chart = st.columns([1, 1], gap="medium")

                with col_notes:
                    with st.container(border=True):
                        st.markdown(
                            '<div class="scout-card-title">'
                            '<span>Recent Patch Balance Changes</span>'
                            '</div>',
                            unsafe_allow_html=True,
                        )
                        changes_all = self.repo.load_patch_changes()
                        if changes_all is not None and not changes_all.empty:
                            champ_changes = changes_all[changes_all["champion"] == sel_champ]
                            if sel_scout_int is not None:
                                champ_changes = champ_changes[champ_changes["patch"].map(patch_season) == sel_scout_int]
                            if champ_changes.empty:
                                st.caption(f"No direct patch balance changes recorded for {sel_champ} in {sel_scout_season}.")
                            else:
                                ch_items = []
                                for _, r in champ_changes.head(4).iterrows():
                                    badge = UIComponents.balance_badge_html(str(r["category"]))
                                    ch_items.append(
                                        f'<div style="margin-bottom: 8px; font-size: 0.82rem; line-height: 1.4;">'
                                        f'{badge} <strong>Patch {r["patch"]}</strong>: {escape(str(r["detail"]))}'
                                        f'</div>'
                                    )
                                st.markdown("".join(ch_items), unsafe_allow_html=True)
                        else:
                            st.caption("No patch changes database available.")

                with col_chart:
                    with st.container(border=True):
                        st.markdown(
                            '<div class="scout-card-title">'
                            '<span>Performance Trendline by Patch</span>'
                            '</div>',
                            unsafe_allow_html=True,
                        )
                        if not champ_data.empty:
                            by_patch = (
                                champ_data.groupby("patch", as_index=False)
                                .agg(games_played=("games_played", "sum"), wins=("wins", "sum"), bans=("bans", "sum"), total_games=("total_games", "sum"))
                                .assign(winrate=lambda d: d["wins"] / d["games_played"].clip(lower=1))
                                .assign(presence=lambda d: (d["games_played"] + d["bans"]) / d["total_games"].clip(lower=1))
                            )
                            by_patch["_sort_key"] = by_patch["patch"].map(patch_sort_key)
                            by_patch = by_patch.sort_values("_sort_key").drop(columns=["_sort_key"])

                            fig = px.line(
                                by_patch,
                                x="patch",
                                y=["winrate", "presence"],
                                labels={"value": "Rate", "variable": "Metric", "patch": "Patch"},
                                markers=True,
                                color_discrete_map={"winrate": "#10b981", "presence": "#38bdf8"},
                            )
                            self._style_plotly_chart(fig)
                            fig.update_layout(
                                yaxis_tickformat=".0%",
                                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, title=None),
                                height=220,
                            )
                            st.plotly_chart(fig, width="stretch", config={"staticPlot": True})
                        else:
                            st.caption("No patch trendline data available.")

        # ════════════════════════════════════════════════════════════════════
        #  TAB 2 — Meta Leaderboard
        # ════════════════════════════════════════════════════════════════════
        with tab_leaderboard:
            if not tab_leaderboard.open:
                pass
            elif pro_all.empty:
                st.info("No data yet — run `python -m ingestion.load_pro_stats` first.")
            else:
                season_tbl_options = season_labels + ["All Seasons"] if season_labels else ["All Seasons"]

                def _on_tbl_season_change() -> None:
                    st.session_state["tbl_patch"] = "All"

                col_season, col_role, col_patch, col_search = st.columns([1.5, 2.0, 1.3, 1.7], vertical_alignment="bottom")
                with col_season:
                    sel_tbl_season = st.selectbox(
                        "Season",
                        season_tbl_options,
                        index=0,
                        key="tbl_season",
                        on_change=_on_tbl_season_change,
                    )

                sel_tbl_int = next((s[0] for s in avail_seasons if s[1] == sel_tbl_season), None)
                if sel_tbl_int is not None:
                    season_pro = pro_all[pro_all["patch"].map(patch_season) == sel_tbl_int]
                else:
                    season_pro = pro_all

                with col_role:
                    sel_role = st.segmented_control(
                        "Role Filter",
                        ["ALL", "TOP", "JG", "MID", "ADC", "SUP"],
                        default="ALL",
                        key="leaderboard_role",
                    ) or "ALL"
                with col_patch:
                    patches = self._get_season_patches(season_pro, sel_tbl_int)
                    patch_options = ["All"] + patches
                    if st.session_state.get("tbl_patch") not in patch_options:
                        st.session_state["tbl_patch"] = "All"
                    tbl_patch = st.selectbox("Patch", patch_options, key="tbl_patch")
                with col_search:
                    tbl_champ_search = st.text_input("Search Champion", "", key="tbl_champ_search")

                table_data = season_pro.copy()
                if tbl_patch != "All":
                    filtered_tbl = table_data[table_data["patch"].map(canonical_patch) == tbl_patch]
                    if not filtered_tbl.empty:
                        table_data = filtered_tbl

                table_data = StatsAnalyzer.collapse_stats(table_data)

                # Filter by Role
                if sel_role != "ALL":
                    norm_r = UI_TO_ROLE.get(sel_role, sel_role.lower())
                    valid_role_champs = {c for c, roles in champ_roles.items() if norm_r in roles}
                    table_data = table_data[table_data["champion"].isin(valid_role_champs)]

                # Filter by Search Text
                if tbl_champ_search:
                    table_data = table_data[
                        table_data["champion"].str.contains(tbl_champ_search, case=False, na=False, regex=False)
                    ]

                if table_data.empty:
                    st.info("No champions match the selected filters.")
                else:
                    table_data["icon"] = table_data["champion"].map(lambda c: self.ddragon.get_icon_url(c))
                    table_data["role"] = table_data["champion"].map(
                        lambda c: " / ".join(r.upper() for r in champ_roles.get(c, ())) or "—"
                    )

                    display_cols = [
                        "icon", "champion", "role", "games_played", "wins", "bans",
                        "presence", "winrate", "kda", "avg_gd15", "avg_dpm"
                    ]
                    avail_cols = [c for c in display_cols if c in table_data.columns]
                    sorted_df = (
                        table_data[avail_cols]
                        .sort_values(["presence", "games_played"], ascending=[False, False])
                        .head(60)
                    )

                    st.dataframe(
                        sorted_df,
                        width="stretch",
                        height=520,
                        column_config={
                            "icon": st.column_config.ImageColumn("", width="small"),
                            "champion": st.column_config.TextColumn("Champion", width="medium"),
                            "role": st.column_config.TextColumn("Role", width="small"),
                            "games_played": st.column_config.NumberColumn("Games", format="%d"),
                            "wins": st.column_config.NumberColumn("Wins", format="%d"),
                            "bans": st.column_config.NumberColumn("Bans", format="%d"),
                            "presence": st.column_config.ProgressColumn("Presence", format="%.0f%%", min_value=0.0, max_value=1.0),
                            "winrate": st.column_config.NumberColumn("Win Rate", format="%.1f%%"),
                            "kda": st.column_config.NumberColumn("KDA", format="%.2f"),
                            "avg_gd15": st.column_config.NumberColumn("GD@15", format="%+d"),
                            "avg_dpm": st.column_config.NumberColumn("DPM", format="%.0f"),
                        },
                        hide_index=True,
                    )
