"""View component for the analytical tabs: Pro Stats and Champion Lookup."""
import pandas as pd
import plotly.express as px
import streamlit as st

from core.patches import canonical_patch, patch_sort_key
from core.stats import StatsAnalyzer
from data.repository import StatsRepository
from data.ddragon import DataDragonClient
from views.components import UIComponents


class AnalyticsTabsView:
    """Renders the Pro Stats and Champion Lookup analytics tabs."""

    def __init__(self, repo: StatsRepository, ddragon: DataDragonClient, champion_colors: dict[str, str]):
        self.repo = repo
        self.ddragon = ddragon
        self.champion_colors = champion_colors

    @staticmethod
    def _style_plotly_chart(fig) -> None:
        """Applies consistent dark-themed minimal layout to Plotly figures."""
        fig.update_layout(
            margin=dict(l=10, r=10, t=10, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )

    @st.fragment
    def render(self, pro_all: pd.DataFrame) -> None:
        st.markdown("---")
        tab_pro, tab_lookup = st.tabs(["Pro Stats", "Champion Lookup"], on_change="rerun")

        # ════════════════════════════════════════════════════════════════════
        #  TAB 1 — Pro Stats
        # ════════════════════════════════════════════════════════════════════
        with tab_pro:
            if not tab_pro.open:
                pass
            elif pro_all.empty:
                st.info("No data yet — run `python -m ingestion.load_pro_stats` first.")
            else:
                col_a, col_b = st.columns(2)
                with col_a:
                    leagues = ["All"] + sorted(pro_all["league"].dropna().unique())
                    sel_league = st.selectbox("League", leagues, key="pro_league")
                with col_b:
                    metric = st.selectbox("Plot metric", ["winrate", "pick_rate"], key="pro_metric")

                filtered_p = pro_all.copy()
                if sel_league != "All":
                    filtered_p = filtered_p[filtered_p["league"] == sel_league]

                min_games_p = st.slider(
                    "Min games played (per patch)", 1,
                    max(int(filtered_p["games_played"].max()), 1), 5,
                    key="pro_min",
                )
                filtered_p = filtered_p[filtered_p["games_played"] >= min_games_p]

                ordered_champs = (
                    filtered_p.groupby("champion")["games_played"]
                    .sum()
                    .sort_values(ascending=False)
                    .index.tolist()
                )

                selected_champs = st.multiselect(
                    "Select champions",
                    options=ordered_champs,
                    default=ordered_champs[:5],
                    key="pro_champs",
                )

                st.markdown(f"**{metric}** by patch"
                            + (f" · league `{sel_league}`" if sel_league != "All" else ""))

                if selected_champs:
                    chart_data = StatsAnalyzer.rates_by_patch(filtered_p[filtered_p["champion"].isin(selected_champs)])
                    fig = px.line(
                        chart_data, x="patch", y=metric, color="champion", markers=True, color_discrete_map=self.champion_colors,
                    )
                    self._style_plotly_chart(fig)
                    st.plotly_chart(fig, width="stretch", config={"staticPlot": True})
                else:
                    st.info("Select at least one champion to display graph.")

                # ── Full Table ──────────────────────────────
                st.markdown("---")
                st.subheader("Detailed Data Breakdown")

                fc1, fc2, fc3 = st.columns(3)
                with fc1:
                    patches = sorted(pro_all["patch"].unique(), key=patch_sort_key, reverse=True)
                    tbl_patch = st.selectbox("Filter Patch", ["All"] + patches, key="tbl_patch")
                with fc2:
                    leagues = sorted(pro_all["league"].dropna().unique())
                    tbl_league = st.selectbox("Filter League", ["All"] + leagues, key="tbl_league")
                with fc3:
                    tbl_champ_search = st.text_input("Search Champion", "", key="tbl_champ")

                table_data = pro_all.copy()
                if tbl_patch != "All":
                    table_data = table_data[table_data["patch"] == tbl_patch]
                if tbl_league != "All":
                    table_data = table_data[table_data["league"] == tbl_league]
                if tbl_champ_search:
                    table_data = table_data[table_data["champion"].str.contains(tbl_champ_search, case=False, na=False, regex=False)]

                styler = (
                    table_data[["champion", "patch", "league", "games_played", "wins", "bans", "presence", "winrate", "kda", "avg_gd15", "avg_dpm"]]
                    .assign(icon=table_data["champion"].map(lambda c: self.ddragon.get_icon_url(c)))
                    [["icon", "champion", "patch", "league", "games_played", "wins", "bans", "presence", "winrate", "kda", "avg_gd15", "avg_dpm"]]
                    .sort_values(["presence", "games_played"], ascending=[False, False])
                    .head(100)
                    .style.format({
                        "winrate":  "{:.1%}",
                        "presence": "{:.1%}",
                        "kda":      "{:.2f}",
                        "avg_gd15": "{:+.1f}",
                        "avg_dpm":  "{:.1f}",
                    })
                )
                try:
                    styler = styler.background_gradient(subset=["winrate"], cmap="RdYlGn", vmin=0.3, vmax=0.7)
                except Exception:
                    pass

                st.dataframe(
                    styler,
                    width="stretch",
                    height=450,
                    column_config={
                        "icon": st.column_config.ImageColumn("", width="medium"),
                    },
                )

        # ════════════════════════════════════════════════════════════════════
        #  TAB 2 — Champion Lookup
        # ════════════════════════════════════════════════════════════════════
        with tab_lookup:
            if not tab_lookup.open:
                pass
            elif pro_all.empty:
                st.info("No data yet — run `python -m ingestion.load_pro_stats` first.")
            else:
                all_champs = sorted(pro_all["champion"].unique())
                sel_champ = st.selectbox("Champion", all_champs, key="cmp_champ")

                st.markdown(
                    UIComponents.champion_icon_with_name_html(sel_champ, self.ddragon.get_icon_url(sel_champ), size=56),
                    unsafe_allow_html=True,
                )

                pro_champ = pro_all[pro_all["champion"] == sel_champ].copy()

                col_a, col_b = st.columns([2, 1])
                with col_a:
                    leagues_avail = ["All"] + sorted(pro_champ["league"].dropna().unique())
                    sel_lk_league = st.selectbox("League", leagues_avail, key="lk_league")

                champ_filtered = (
                    pro_champ if sel_lk_league == "All"
                    else pro_champ[pro_champ["league"] == sel_lk_league]
                )

                by_patch = (
                    champ_filtered.groupby("patch")
                    .agg(games_played=("games_played", "sum"), wins=("wins", "sum"))
                    .assign(winrate=lambda d: d["wins"] / d["games_played"].clip(lower=1))
                )
                by_patch = by_patch.loc[sorted(by_patch.index, key=patch_sort_key)]

                champ_color = self.champion_colors.get(sel_champ, "#c89b3c")

                col_wr, col_pr = st.columns(2)
                with col_wr:
                    st.subheader(f"{sel_champ} — winrate by patch")
                    if by_patch.empty:
                        st.info("No data.")
                    else:
                        fig_wr = px.line(
                            by_patch.reset_index(), x="patch", y="winrate", markers=True,
                            color_discrete_sequence=[champ_color],
                        )
                        self._style_plotly_chart(fig_wr)
                        st.plotly_chart(fig_wr, width="stretch", config={"staticPlot": True})

                with col_pr:
                    st.subheader(f"{sel_champ} — games played by patch")
                    if by_patch.empty:
                        st.info("No data.")
                    else:
                        fig_pr = px.line(
                            by_patch.reset_index(), x="patch", y="games_played", markers=True,
                            color_discrete_sequence=[champ_color],
                        )
                        self._style_plotly_chart(fig_pr)
                        st.plotly_chart(fig_pr, width="stretch", config={"staticPlot": True})

                st.markdown("---")
                st.subheader("Recent balance changes")

                changes_all = self.repo.load_patch_changes()
                if changes_all.empty:
                    st.info(
                        "No balance-change data — run "
                        "`python -m ingestion.patch_notes --year 2025` "
                        "then `python -m ingestion.load_patch_changes`."
                    )
                else:
                    champ_changes = changes_all[changes_all["champion"] == sel_champ]
                    ingested = ", ".join(sorted(changes_all["patch"].map(canonical_patch).unique(), key=patch_sort_key, reverse=True))
                    if champ_changes.empty:
                        st.caption(f"No balance changes recorded for {sel_champ} in ingested patches ({ingested}).")
                    else:
                        for _, r in champ_changes.iterrows():
                            badge = UIComponents.balance_badge_html(r['category'])
                            st.markdown(
                                f"{badge} **`{canonical_patch(r['patch'])}`** — {r['detail']}",
                                unsafe_allow_html=True,
                            )

                st.markdown("---")
                st.subheader("Full breakdown by patch & league")
                if champ_filtered.empty:
                    st.info("No data for this champion / league combination.")
                else:
                    breakdown_df = champ_filtered[["patch", "league", "games_played", "wins", "winrate", "pick_rate"]].copy()
                    breakdown_df["_sort_key"] = breakdown_df["patch"].map(patch_sort_key)
                    breakdown_df = (
                        breakdown_df.sort_values(["_sort_key", "games_played"], ascending=[False, False])
                        .drop(columns=["_sort_key"])
                    )
                    st.dataframe(
                        breakdown_df
                        .style.format({"winrate": "{:.1%}", "pick_rate": "{:.1%}"})
                        .background_gradient(subset=["winrate"], cmap="RdYlGn", vmin=0.3, vmax=0.7),
                        width="stretch",
                    )
