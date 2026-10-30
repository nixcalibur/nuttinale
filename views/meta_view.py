"""View component for Current META by Role overview and interactive explanation drawer."""
import pandas as pd
import streamlit as st

from core.patches import canonical_patch, patch_sort_key
from core.stats import StatsAnalyzer
from core.explainer import ChampionExplainer
from data.repository import MAJOR_LEAGUES, StatsRepository
from data.ddragon import DataDragonClient
from views.components import UIComponents


class RoleMetaView:
    """Renders the top-of-page Current META by Role overview and click-to-explain drawer."""

    def __init__(self, repo: StatsRepository, ddragon: DataDragonClient):
        self.repo = repo
        self.ddragon = ddragon

    @st.fragment
    def render(self, pro_all: pd.DataFrame) -> None:
        st.markdown('<div id="current-meta" class="meta-section-anchor"></div>', unsafe_allow_html=True)
        meta_col1, meta_col2, meta_col3 = st.columns([2.6, 1.2, 1.2], vertical_alignment="bottom")
        with meta_col1:
            st.markdown("### META")
            st.caption("Top competitive staples per role ranked by presence & winrate. Click any champion to see why it is meta.")
        with meta_col2:
            meta_league = st.selectbox("League", ["All Major"] + MAJOR_LEAGUES, key="meta_league")
        avail_meta_patches = sorted(pro_all["patch"].map(canonical_patch).unique(), key=patch_sort_key, reverse=True)
        with meta_col3:
            meta_patch = st.selectbox(
                "Patch",
                avail_meta_patches,
                index=0 if avail_meta_patches else 0,
                key="meta_patch",
            )

        if st.session_state.get("meta_league_prev") != meta_league or st.session_state.get("meta_patch_prev") != meta_patch:
            st.session_state.meta_why_champ = None
            st.session_state.meta_why_role = None
            st.session_state.meta_league_prev = meta_league
            st.session_state.meta_patch_prev = meta_patch

        meta_df = pro_all.copy()
        if meta_league != "All Major":
            meta_df = meta_df[meta_df["league"] == meta_league]

        champ_roles = self.repo.load_champion_roles()
        role_metas = StatsAnalyzer.generate_role_meta(meta_df, champ_roles, patch=meta_patch, min_champs=5)

        st.session_state.setdefault("meta_why_champ", None)
        st.session_state.setdefault("meta_why_role", None)

        if role_metas:
            st.markdown('<div class="meta-grid-spacer"></div>', unsafe_allow_html=True)
            role_cols = st.columns(len(role_metas), gap="medium")
            for col, rdata in zip(role_cols, role_metas):
                with col, st.container(border=True):
                    st.markdown(
                        f'<div class="meta-role-header">'
                        f'<span class="meta-role-title">{rdata["label"]}</span>'
                        f'<span class="meta-role-subtitle">Top {len(rdata["champions"])} Picks</span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                    for idx, cinfo in enumerate(rdata["champions"], 1):
                        champ_name = cinfo["champion"]
                        c_url = self.ddragon.get_icon_url(champ_name)
                        r_ico, r_name, r_stat = st.columns([1.1, 2.5, 2.0], vertical_alignment="center")
                        with r_ico:
                            st.markdown(UIComponents.brief_rank_icon_html(idx, c_url, size=42), unsafe_allow_html=True)
                        with r_name:
                            if st.button(champ_name, key=f"meta_btn_{rdata['role_key']}_{champ_name}_{idx}", type="tertiary", width="stretch"):
                                st.session_state.meta_why_champ = champ_name
                                st.session_state.meta_why_role = rdata["label"]
                        with r_stat:
                            st.markdown(UIComponents.render_meta_stat_pills_html(cinfo["presence"], cinfo["winrate"]), unsafe_allow_html=True)

            meta_why_champ = st.session_state.get("meta_why_champ")
            if meta_why_champ:
                patch = meta_patch
                league = None if meta_league == "All Major" else meta_league
                drafts = self.repo.load_drafts()
                changes = self.repo.load_patch_changes()
                role_label = st.session_state.get("meta_why_role", "Meta")

                combined_bullets = ChampionExplainer.explain_meta_champion(
                    meta_why_champ, patch, league, meta_df, drafts, changes, champ_roles
                )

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
                        if st.button("Close", key="close_meta_why_champ", type="secondary"):
                            st.session_state.meta_why_champ = None
                            st.rerun(scope="fragment")
                    st.caption(f"Meta Context: {meta_league} · Patch {patch} · {role_label} Priority")
                    if not combined_bullets:
                        st.caption("Strong champion presence and competitive winrate.")
                    else:
                        for b in combined_bullets:
                            st.markdown(f"- {b}")
        st.markdown('<div class="meta-section-footer"></div>', unsafe_allow_html=True)
