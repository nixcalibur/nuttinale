"""View component for the Live Draft Assistant League Pick & Ban Arena."""
import pandas as pd
import streamlit as st

from core.patches import patch_sort_key
from core.stats import StatsAnalyzer
from core.draft_engine import (
    ALL_ROLES,
    DraftEngine,
)
from core.matchup_engine import MatchupEngine
from core.explainer import ChampionExplainer
from data.repository import MAJOR_LEAGUES, StatsRepository
from data.ddragon import DataDragonClient
from views.components import UIComponents

DRAFT_KEYS = [f"{s}{a}{i}" for s in ("b", "r") for a in ("b", "p") for i in range(1, 6)]


class DraftArenaView:
    """Renders the 3-column in-game pick & ban draft arena, turn manager, and recommendations."""

    def __init__(self, repo: StatsRepository, ddragon: DataDragonClient):
        self.repo = repo
        self.ddragon = ddragon

    @staticmethod
    def _init_session_state() -> None:
        for k in DRAFT_KEYS:
            st.session_state.setdefault(k, None)

    @staticmethod
    def reset_draft_slots() -> None:
        for k in DRAFT_KEYS:
            st.session_state[k] = None
        st.session_state.pop("blue_role_order", None)
        st.session_state.pop("red_role_order", None)

    @staticmethod
    def set_team_role_order(side: str, new_order: list[str]) -> None:
        key = f"{side.lower()}_role_order"
        st.session_state[key] = new_order

    @staticmethod
    def lock_in_champion(target_key: str, champ_name: str | None) -> None:
        if champ_name:
            st.session_state[target_key] = champ_name
            st.session_state.pop(f"search_pool_{target_key}", None)

    @st.fragment
    def render(self, pro_all: pd.DataFrame) -> None:
        st.markdown("---")
        st.markdown('<div id="draft-assistant"></div>', unsafe_allow_html=True)
        st.markdown("### Live Draft Assistant")
        st.caption("Real-time snake draft pick & ban arena with pro priority recommendations.")

        drafts = self.repo.load_drafts()
        if drafts.empty:
            st.info("No draft data — run `python -m ingestion.oracle_elixir --csv <oe.csv>` (writes pro_drafts.csv).")
            return
        if pro_all.empty:
            st.info("No data yet — run `python -m ingestion.load_pro_stats` first.")
            return

        self._init_session_state()

        common_patches = set(drafts["patch"].unique()).intersection(pro_all["patch"].unique())
        patches = sorted(common_patches or drafts["patch"].unique(), key=patch_sort_key, reverse=True)
        champs = sorted(pro_all["champion"].dropna().unique())

        # ── Top Toolbar ──
        c1, c2, c3 = st.columns([2, 2, 1.2], vertical_alignment="bottom")
        with c1:
            d_patch = st.selectbox("Patch", patches, key="draft_patch")
        with c2:
            d_league = st.selectbox("League", ["All Major"] + MAJOR_LEAGUES, key="draft_league")
        with c3:
            st.button("Reset Draft", on_click=self.reset_draft_slots, type="secondary", width="stretch")

        first = "Blue"
        all_taken = {st.session_state.get(k) for k in DRAFT_KEYS if st.session_state.get(k)}

        blue = {f"ban{i}": st.session_state.get(f"bb{i}") for i in range(1, 6)}
        blue.update({f"pick{i}": st.session_state.get(f"bp{i}") for i in range(1, 6)})
        red = {f"ban{i}": st.session_state.get(f"rb{i}") for i in range(1, 6)}
        red.update({f"pick{i}": st.session_state.get(f"rp{i}") for i in range(1, 6)})

        turn_info = DraftEngine.current_turn_info(first, blue, red)
        champ_roles = self.repo.load_champion_roles()
        blue_fp_badge = '<span class="stat-badge priority">FIRST PICK</span>'

        col_blue, col_center, col_red = st.columns([2.8, 5.2, 2.8])

        # ── Left: Blue Team ──
        with col_blue:
            with st.container():
                bb_htmls = []
                for i in range(1, 6):
                    if i == 4:
                        bb_htmls.append('<div class="lol-bans-divider"></div>')
                    c_val = blue.get(f"ban{i}")
                    is_act = (not turn_info["complete"]) and turn_info["action"] == "ban" and turn_info["side"] == "Blue" and turn_info["n"] == i
                    bb_htmls.append(UIComponents.render_lol_ban_slot_html(f"B{i}", c_val, self.ddragon.get_icon_url(c_val) if c_val else None, is_act, "Blue"))

                if turn_info["complete"]:
                    blue_picks_list = [blue.get(f"pick{i}") for i in range(1, 6) if blue.get(f"pick{i}")]
                    stored_blue = st.session_state.get("blue_role_order")
                    if not stored_blue or set(stored_blue) != set(blue_picks_list) or len(stored_blue) != 5:
                        assigned_blue = DraftEngine.assign_team_roles(blue_picks_list, champ_roles)
                        stored_blue = [c for _, c in assigned_blue]
                        st.session_state["blue_role_order"] = stored_blue

                    blue_head_html = (
                        f'<div class="lol-team-box blue" style="padding-bottom: 12px; margin-bottom: 8px;">'
                        f'<div class="lol-team-header">'
                        f'<span class="lol-team-name blue">Blue Team</span>'
                        f'{blue_fp_badge}'
                        f'</div>'
                        f'<div class="lol-bans-section">'
                        f'<div class="lol-bans-title">Bans (1–3 &bull; 4–5)</div>'
                        f'<div class="lol-bans-track">{"".join(bb_htmls)}</div>'
                        f'</div>'
                        f'<div class="lol-bans-title" style="margin-top: 10px;">Picks (TOP &bull; JG &bull; MID &bull; ADC &bull; SUP)</div>'
                        f'</div>'
                    )
                    st.markdown(blue_head_html, unsafe_allow_html=True)
                    stored_blue = UIComponents.render_completed_team_lineup(
                        side="Blue",
                        role_order=stored_blue,
                        icon_getter=self.ddragon.get_icon_url,
                        on_reorder=lambda o: self.set_team_role_order("Blue", o),
                    )
                    st.session_state["blue_role_order"] = stored_blue
                else:
                    bp_htmls = []
                    for i in range(1, 6):
                        c_val = blue.get(f"pick{i}")
                        is_act = turn_info["action"] == "pick" and turn_info["side"] == "Blue" and turn_info["n"] == i
                        bp_htmls.append(UIComponents.render_lol_pick_card_html(f"Pick {i}", c_val, self.ddragon.get_icon_url(c_val) if c_val else None, is_act, "Blue"))

                    blue_card_html = (
                        f'<div class="lol-team-box blue">'
                        f'<div class="lol-team-header">'
                        f'<span class="lol-team-name blue">Blue Team</span>'
                        f'{blue_fp_badge}'
                        f'</div>'
                        f'<div class="lol-bans-section">'
                        f'<div class="lol-bans-title">Bans (1–3 &bull; 4–5)</div>'
                        f'<div class="lol-bans-track">{"".join(bb_htmls)}</div>'
                        f'</div>'
                        f'<div class="lol-bans-title" style="margin-top: 10px;">Picks</div>'
                        f'<div class="lol-pick-list">{"".join(bp_htmls)}</div>'
                        f'</div>'
                    )
                    st.markdown(blue_card_html, unsafe_allow_html=True)

        # ── Right: Red Team ──
        with col_red:
            with st.container():
                rb_htmls = []
                for i in range(1, 6):
                    if i == 4:
                        rb_htmls.append('<div class="lol-bans-divider"></div>')
                    c_val = red.get(f"ban{i}")
                    is_act = (not turn_info["complete"]) and turn_info["action"] == "ban" and turn_info["side"] == "Red" and turn_info["n"] == i
                    rb_htmls.append(UIComponents.render_lol_ban_slot_html(f"R{i}", c_val, self.ddragon.get_icon_url(c_val) if c_val else None, is_act, "Red"))

                if turn_info["complete"]:
                    red_picks_list = [red.get(f"pick{i}") for i in range(1, 6) if red.get(f"pick{i}")]
                    stored_red = st.session_state.get("red_role_order")
                    if not stored_red or set(stored_red) != set(red_picks_list) or len(stored_red) != 5:
                        assigned_red = DraftEngine.assign_team_roles(red_picks_list, champ_roles)
                        stored_red = [c for _, c in assigned_red]
                        st.session_state["red_role_order"] = stored_red

                    red_head_html = (
                        f'<div class="lol-team-box red" style="padding-bottom: 12px; margin-bottom: 8px;">'
                        f'<div class="lol-team-header">'
                        f'<span></span>'
                        f'<span class="lol-team-name red">Red Team</span>'
                        f'</div>'
                        f'<div class="lol-bans-section">'
                        f'<div class="lol-bans-title" style="text-align: right;">Bans (1–3 &bull; 4–5)</div>'
                        f'<div class="lol-bans-track" style="justify-content: flex-end;">{"".join(rb_htmls)}</div>'
                        f'</div>'
                        f'<div class="lol-bans-title" style="text-align: right; margin-top: 10px;">Picks (TOP &bull; JG &bull; MID &bull; ADC &bull; SUP)</div>'
                        f'</div>'
                    )
                    st.markdown(red_head_html, unsafe_allow_html=True)
                    stored_red = UIComponents.render_completed_team_lineup(
                        side="Red",
                        role_order=stored_red,
                        icon_getter=self.ddragon.get_icon_url,
                        on_reorder=lambda o: self.set_team_role_order("Red", o),
                    )
                    st.session_state["red_role_order"] = stored_red
                else:
                    rp_htmls = []
                    for i in range(1, 6):
                        c_val = red.get(f"pick{i}")
                        is_act = turn_info["action"] == "pick" and turn_info["side"] == "Red" and turn_info["n"] == i
                        rp_htmls.append(UIComponents.render_lol_pick_card_html(f"Pick {i}", c_val, self.ddragon.get_icon_url(c_val) if c_val else None, is_act, "Red"))

                    red_card_html = (
                        f'<div class="lol-team-box red">'
                        f'<div class="lol-team-header">'
                        f'<span></span>'
                        f'<span class="lol-team-name red">Red Team</span>'
                        f'</div>'
                        f'<div class="lol-bans-section">'
                        f'<div class="lol-bans-title" style="text-align: right;">Bans (1–3 &bull; 4–5)</div>'
                        f'<div class="lol-bans-track" style="justify-content: flex-end;">{"".join(rb_htmls)}</div>'
                        f'</div>'
                        f'<div class="lol-bans-title" style="text-align: right; margin-top: 10px;">Picks</div>'
                        f'<div class="lol-pick-list">{"".join(rp_htmls)}</div>'
                        f'</div>'
                    )
                    st.markdown(red_card_html, unsafe_allow_html=True)

        # ── Center: Stage Command, Turn Tracker & Recommendations ──
        with col_center:
            if turn_info["complete"]:
                stats = pro_all[pro_all["patch"] == d_patch]
                if d_league != "All Major":
                    stats = stats[stats["league"] == d_league]
                else:
                    stats = StatsAnalyzer.collapse_stats(stats)

                blue_picks_list = [blue.get(f"pick{i}") for i in range(1, 6) if blue.get(f"pick{i}")]
                red_picks_list = [red.get(f"pick{i}") for i in range(1, 6) if red.get(f"pick{i}")]

                stored_blue = st.session_state.get("blue_role_order", [])
                stored_red = st.session_state.get("red_role_order", [])
                roles_order = ["TOP", "JG", "MID", "ADC", "SUP"]

                blue_roles_map = dict(zip(roles_order, stored_blue)) if len(stored_blue) == 5 else None
                red_roles_map = dict(zip(roles_order, stored_red)) if len(stored_red) == 5 else None

                analysis = DraftEngine.analyze_completed_draft(
                    blue_picks_list,
                    red_picks_list,
                    stats,
                    champ_roles,
                    blue_roles=blue_roles_map,
                    red_roles=red_roles_map,
                )

                st.markdown(
                    '<div class="lol-turn-banner">'
                    '<div class="lol-turn-header" style="color: #10b981;">Draft Complete &bull; Match Verdict</div>'
                    '<div class="lol-turn-main" style="color: #c89b3c;">COMPOSITION ANALYSIS & WIN PROBABILITY</div>'
                    '</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(UIComponents.render_draft_verdict_html(analysis), unsafe_allow_html=True)
            else:
                active_side = turn_info["side"]
                active_action = turn_info["action"]
                active_n = turn_info["n"]
                active_key = DraftEngine.slot_key(active_action, active_side, active_n)
                side_color = "#00b4d8" if active_side == "Blue" else "#f43f5e"

                st.markdown(
                    f'<div class="lol-turn-banner">'
                    f'<div class="lol-turn-header">{turn_info["phase"].upper()} &bull; TURN {turn_info["turn"]} OF {turn_info["total"]}</div>'
                    f'<div class="lol-turn-main" style="color: {side_color};">'
                    f'{active_side.upper()} TEAM {active_action.upper()} {active_n}'
                    f'</div>'
                    f'{UIComponents.render_snake_progress_html(turn_info["turn"], turn_info["total"], active_side)}'
                    f'</div>',
                    unsafe_allow_html=True,
                )

                # Recommendations for active turn
                stats = pro_all[pro_all["patch"] == d_patch]
                if d_league != "All Major":
                    stats = stats[stats["league"] == d_league]
                else:
                    stats = StatsAnalyzer.collapse_stats(stats)
                dsub = drafts[drafts["patch"] == d_patch]
                if d_league != "All Major":
                    dsub = dsub[dsub["league"] == d_league]
                is_fp = active_action == "pick" and active_side == first and active_n == 1

                open_roles = DraftEngine.target_open_roles(active_action, active_side, blue, red, champ_roles)
                picks = DraftEngine.suggest_next(
                    all_taken,
                    stats,
                    first_pick=is_fp,
                    first_pick_rate=DraftEngine.first_pick_rates(dsub),
                    open_roles=open_roles,
                    champ_roles=champ_roles,
                    n=5,
                    show_presence=False,
                )

                changes = self.repo.load_patch_changes()
                league_arg = None if d_league == "All Major" else d_league
                recommendations = UIComponents.build_turn_recommendations(
                    picks=picks,
                    active_side=active_side,
                    active_action=active_action,
                    active_n=active_n,
                    why_getter=lambda c: ChampionExplainer.draft_recommendation_reasons(
                        c, d_patch, league_arg, stats, dsub, changes, champ_roles
                    ),
                )

                open_role_str = " · ".join(r.upper() for r in ALL_ROLES if r in open_roles)
                target_desc = "Team" if active_action == "pick" else "Opponent"
                st.markdown(
                    f"**Champion Pool — Select for {active_side} {active_action.capitalize()} {active_n}** "
                    f"<span style='color: #94a3b8; font-weight: 400; font-size: 0.82em;'>({target_desc} Open: {open_role_str})</span>",
                    unsafe_allow_html=True,
                )
                UIComponents.render_champion_select_grid(
                    champs=champs,
                    all_taken=all_taken,
                    champ_roles=champ_roles,
                    icon_getter=self.ddragon.get_icon_url,
                    active_side=active_side,
                    active_action=active_action,
                    active_n=active_n,
                    active_key=active_key,
                    on_lock=self.lock_in_champion,
                    recommendations=recommendations,
                )

        # ── Bottom Section: Champion Relationship, Counter Web & Tactical Matrix ──
        blue_picks_list = [blue.get(f"pick{i}") for i in range(1, 6) if blue.get(f"pick{i}")]
        red_picks_list = [red.get(f"pick{i}") for i in range(1, 6) if red.get(f"pick{i}")]

        if blue_picks_list and red_picks_list:
            stats = pro_all[pro_all["patch"] == d_patch]
            if d_league != "All Major":
                stats = stats[stats["league"] == d_league]
            else:
                stats = StatsAnalyzer.collapse_stats(stats)
            dsub = drafts[drafts["patch"] == d_patch]
            if d_league != "All Major":
                dsub = dsub[dsub["league"] == d_league]

            stored_blue = st.session_state.get("blue_role_order", [])
            stored_red = st.session_state.get("red_role_order", [])
            roles_order = ["TOP", "JG", "MID", "ADC", "SUP"]
            b_role_map = dict(zip(roles_order, stored_blue)) if len(stored_blue) == 5 else None
            r_role_map = dict(zip(roles_order, stored_red)) if len(stored_red) == 5 else None

            matchup_data = MatchupEngine.analyze_relationships(
                blue_picks=blue_picks_list,
                red_picks=red_picks_list,
                blue_roles=b_role_map,
                red_roles=r_role_map,
                stats_df=stats,
                drafts_df=dsub,
                champ_roles=champ_roles,
            )

            st.markdown("---")
            st.markdown("### Matchup & Relationship Intelligence")
            st.caption("Cross-champion counters, lane waveclear priority, jungle clear tempo, and 10-dimension tactical matrix.")

            UIComponents.render_relationship_board(
                matchup_data=matchup_data,
                icon_getter=self.ddragon.get_icon_url,
            )
