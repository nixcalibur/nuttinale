"""
Streamlit dashboard for LoL champion stats.

Run with:
    streamlit run dashboard.py
"""
import os
from html import escape

import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
from explanation import explain_priority

from brief import generate_pro_play_brief, rates_by_patch, summarize
from draft import first_pick_rates, next_open_slot, suggest_next
from patches import canonical_patch, patch_sort_key

load_dotenv()
pd.set_option("styler.render.max_elements", 1_000_000)

# ── page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="LoL Champion Stats",
    page_icon="⚔️",
    layout="wide",
)

# ── custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');

    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    [data-testid="metric-container"] {
        background: #1a1a2e;
        border: 1px solid #2d2d4e;
        border-radius: 10px;
        padding: 16px;
    }
    [data-testid="metric-container"] label { color: #8888aa; font-size: 0.75rem; }
    [data-testid="metric-container"] [data-testid="stMetricValue"] {
        color: #c89b3c;
        font-size: 1.8rem;
        font-weight: 700;
    }

    .stTabs [data-baseweb="tab-list"] { gap: 8px; }
    .stTabs [data-baseweb="tab"] {
        background: #12122a;
        border-radius: 8px 8px 0 0;
        color: #8888aa;
        padding: 8px 20px;
    }
    .stTabs [aria-selected="true"] {
        background: #1a1a3e;
        color: #c89b3c;
        border-bottom: 2px solid #c89b3c;
    }

    .hero {
        background: linear-gradient(135deg, #0a0a1a 0%, #12122a 50%, #1a0a2e 100%);
        padding: 28px 32px;
        border-radius: 14px;
        border: 1px solid #2d2d4e;
        margin-bottom: 24px;
    }
    .hero h1 { color: #c89b3c; margin: 0; font-size: 2rem; }
    .hero p  { color: #8888aa; margin: 6px 0 0; font-size: 0.9rem; }

    /* ── brief cards ── */
    .brief-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 12px;
        align-items: stretch;
    }
    .brief-card {
        background: #161622;
        border: 1px solid #2d2d4e;
        border-radius: 14px;
        padding: 18px 20px;
        height: 100%;
        min-height: 200px;
        display: flex;
        flex-direction: column;
        box-sizing: border-box;
    }
    .brief-card .chips { flex: 1; }
    .brief-card .note {
        color: #8888aa; font-size: 0.75rem; margin-top: auto; padding-top: 12px;
    }
    .brief-card {
        background: #161622;
        border: 1px solid #2d2d4e;
        border-radius: 14px;
        padding: 18px 20px;
        height: 100%;
        min-height: 180px;
        display: flex;
        flex-direction: column;
        box-sizing: border-box;
    }
    .brief-card .head {
        display: flex; align-items: center; gap: 8px; margin-bottom: 12px;
    }
    .brief-card .ico { font-size: 1.25rem; line-height: 1; }
    .brief-card .label {
        text-transform: uppercase;
        letter-spacing: 0.08em;
        font-size: 0.7rem;
        font-weight: 700;
        color: #c89b3c;
    }
    .brief-card .chips {
        flex: 1;
        display: flex;
        flex-direction: column;
        gap: 6px;
    }
    .brief-card .note {
        color: #8888aa; font-size: 0.75rem; margin-top: auto; padding-top: 12px;
    }
    .chip-rank {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 18px;
        height: 18px;
        margin-right: 4px;
        border-radius: 50%;
        background: #2d2d4e;
        color: #c89b3c;
        font-size: 0.7rem;
        font-weight: 700;
    }
    .chip {
        display: flex;
        align-items: center;
        width: 100%;
        box-sizing: border-box;
        background: #1f1f33;
        border: 1px solid #2d2d4e;
        border-radius: 999px;
        padding: 3px 12px 3px 4px;
        margin: 0;
        font-size: 0.85rem; color: #e8e8f0;
        white-space: nowrap;
    }
    .chip img { border-radius: 50%; margin-right: 6px; background: #2d2d4e; }
    .chip-league {
        color: #8888aa;
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 0.05em;
        margin-left: 8px;
        padding: 1px 7px;
        border: 1px solid #2d2d4e;
        border-radius: 6px;
        background: #191928;
    }
    .chip b { color: #c89b3c; margin-left: 6px; font-weight: 600; }
</style>
""", unsafe_allow_html=True)


# ── DB connection ─────────────────────────────────────────────────────────────
MAJOR_LEAGUES = ["LCK", "LPL", "LEC", "LCS"]
_db_url = os.environ.get("DATABASE_URL")
if not _db_url:
    st.error("DATABASE_URL not set in .env")
    st.stop()


@st.cache_resource
def get_engine():
    return create_engine(_db_url)


@st.cache_data(ttl=120)
def load_pro(_engine) -> pd.DataFrame:
    sql = text(
        "SELECT champion, patch, league, games_played, wins, bans, total_games, "
        "winrate, pick_rate, ban_rate, presence, kda, avg_dpm, avg_gd15 "
        "FROM pro_champion_stats "
        "WHERE league IN ('LCK', 'LPL', 'LEC', 'LCS') "
        "ORDER BY games_played DESC"
    )
    with _engine.connect() as conn:
        df = pd.read_sql(sql, conn)
    df["patch"] = df["patch"].map(canonical_patch)
    return df


@st.cache_data(ttl=120)
def load_drafts_file(path: str = "pro_drafts.csv") -> pd.DataFrame:
    if not os.path.exists(path):
        return pd.DataFrame()
    df = pd.read_csv(path)
    df["patch"] = df["patch"].map(canonical_patch)
    return df


engine = get_engine()


# ── champion icons (Riot Data Dragon CDN) ─────────────────────────────────────
@st.cache_data(ttl=86400)
def champ_icon_map() -> dict:
    """Display-name -> square icon URL, built from the current Data Dragon patch."""
    import requests
    try:
        ver = requests.get("https://ddragon.leagueoflegends.com/api/versions.json", timeout=5).json()[0]
        data = requests.get(
            f"https://ddragon.leagueoflegends.com/cdn/{ver}/data/en_US/champion.json", timeout=5
        ).json()["data"]
        base = f"https://ddragon.leagueoflegends.com/cdn/{ver}/img/champion"
        return {c["name"]: f"{base}/{cid}.png" for cid, c in data.items()}
    except Exception:
        return {}


@st.cache_data(ttl=86400)
def icon_url(champ: str) -> str:
    m = champ_icon_map()
    if champ in m:
        return m[champ]
    # fallback: strip apostrophes/spaces (e.g. "Kai'Sa" -> "Kaisa")
    return m.get(champ.replace("'", "").replace(".", "").replace(" ", ""), "")


def icon_html(champ: str, size: int = 22) -> str:
    url = icon_url(champ)
    name = escape(champ)
    if not url:
        return name
    return (
        f'<img src="{escape(url, quote=True)}" width="{size}" height="{size}" '
        f'style="border-radius:6px;vertical-align:-{size//4}px;margin-right:4px"/>{name}'
    )

_pro_all = load_pro(engine)
_pallete = px.colors.qualitative.Dark24 + px.colors.qualitative.Light24
_unique__champs = sorted(_pro_all["champion"].unique())
champion_colors = {
    champ: _pallete[i % len(_pallete)]
    for i, champ in enumerate(_unique__champs)
}

# ── hero header ───────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
    <h1>⚔️ LoL Pro Champion Stats</h1>
    <p>Pro play pick rate & winrate · Powered by Oracle's Elixir</p>
</div>
""", unsafe_allow_html=True)

# ── top-level metrics ─────────────────────────────────────────────────────────
summary = summarize(_pro_all)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Stat Rows",      f"{summary['pro_rows']:,}")
c2.metric("Champions",      f"{summary['pro_champs']:,}")
c3.metric("Patches",        f"{summary['pro_patches']:,}")
c4.metric("Leagues",        f"{summary['pro_leagues']:,}")

st.markdown("---")

# ── Pro Play Brief Section ───────────────────────────────────────────────────
col_b1, col_b2 = st.columns([3, 1])
with col_b1:
    st.markdown("### 📰 Pro Play Brief")
    st.caption("Key takeaways generated from match data")
with col_b2:
    brief_league = st.selectbox("Brief League", ["All Major"] + MAJOR_LEAGUES, key="brief_league")

# Filter brief data by selected league
pro_brief_data = load_pro(engine)
if brief_league != "All Major":
    pro_brief_data = pro_brief_data[pro_brief_data["league"] == brief_league]

brief_items = generate_pro_play_brief(pro_brief_data)

if brief_items:
    cards = []
    for item in brief_items:
        chips_html = "".join(
            f'<span class="chip"><span class="chip-rank">{rank}</span>'
            f'{icon_html(champ, 22)}'
            f'<span class="chip-league">{escape(str(league))}</span>'
            f'<b>{escape(str(stat))}</b></span>'
            for rank, (champ, stat, league) in enumerate(item["chips"], start=1)
        )   
        cards.append(
            f'<div class="brief-card">'
            f'<div class="head"><span class="ico">{escape(item["icon"])}</span>'
            f'<span class="label">{escape(item["label"])}</span></div>'
            f'<div class="chips">{chips_html}</div>'
            f'<div class="note">{escape(item["note"])}</div>'
            f'</div>'
        )
    st.markdown(
        f'<div class="brief-grid">{"".join(cards)}</div>',
        unsafe_allow_html=True,
    )
else:
    st.info("No brief data for the selected league.")

st.markdown("---")

# champs that appear on any brief card
brief_champs = []
for item in brief_items:
    for champ, _, _ in item["chips"]:
        if champ not in brief_champs:
            brief_champs.append(champ)

if brief_champs:
    why_champ = st.pills("Why is this prioritized?", brief_champs, key="why_champ")
    if why_champ:
        # latest patch from the filtered brief data
        patches = sorted(pro_brief_data["patch"].unique(), key=patch_sort_key, reverse=True)
        patch = patches[0]
        league = None if brief_league == "All Major" else brief_league
        drafts = load_drafts_file()
        # empty changes for now is fine
        changes = pd.DataFrame(columns=["patch", "champion", "category", "detail"])
        bullets = explain_priority(
            why_champ, patch, league, pro_brief_data, drafts, changes
        )
        st.subheader(f"Why {why_champ}?")
        if not bullets:
            st.caption("Not enough signal.")
        else:
            for b in bullets:
                st.markdown(f"- {b}")


# ── tabs ──────────────────────────────────────────────────────────────────────
tab_pro, tab_lookup, tab_draft = st.tabs(["🎙️ Pro Stats", "🔍 Champion Lookup", "Draft"])


# ════════════════════════════════════════════════════════════════════════
#  TAB 1 — Pro stats
# ════════════════════════════════════════════════════════════════════════
with tab_pro:
    pro = load_pro(engine)

    if pro.empty:
        st.info("No data yet — run `python -m ingestion.load_pro_stats` first.")
    else:
        col_a, col_b = st.columns(2)
        with col_a:
            leagues = ["All"] + sorted(pro["league"].dropna().unique())
            sel_league = st.selectbox("League", leagues, key="pro_league")
        with col_b:
            metric = st.selectbox("Plot metric", ["winrate", "pick_rate"], key="pro_metric")

        filtered_p = pro.copy()
        if sel_league != "All":
            filtered_p = filtered_p[filtered_p["league"] == sel_league]

        min_games_p = st.slider(
            "Min games played (per patch)", 1,
            max(int(filtered_p["games_played"].max()), 1), 5,
            key="pro_min",
        )
        filtered_p = filtered_p[filtered_p["games_played"] >= min_games_p]

        # ── line chart: user-selected champions' metric across patches ───────
        # 1. Champion list ordered by popularity (most-played first)
        ordered_champs = (
            filtered_p.groupby("champion")["games_played"]
            .sum()
            .sort_values(ascending=False)
            .index.tolist()
        )

        # 2. Let the user pick which champions to compare, defaulting to the
        #    top 5 so the chart isn't empty on first load
        selected_champs = st.multiselect(
            "Select champions",
            options=ordered_champs,
            default=ordered_champs[:5],
            key="pro_champs",
        )

        st.markdown(f"**{metric}** by patch"
                    + (f" · league `{sel_league}`" if sel_league != "All" else ""))

        # 3. Filter and plot only the selected champions
        if selected_champs:
            chart_data = rates_by_patch(filtered_p[filtered_p["champion"].isin(selected_champs)])
            fig = px.line(
                chart_data, x="patch", y=metric, color="champion", markers=True, color_discrete_map=champion_colors,
            )
            fig.update_layout(
                margin=dict(l=10, r=10, t=10, b=10),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig, width="stretch", config={"staticPlot": True})
        else:
            st.info("Select at least one champion to display graph.")


                # ── Scatter Chart: Priority (Presence) vs Performance (Winrate) ──────
        st.markdown("---")
        st.subheader("🎯 Meta vs Performance Matrix")
        st.caption("X-axis: Presence (Priority) | Y-axis: Win Rate (Performance)")

              # Patch and League selectors for Matrix
        col_m1, col_m2 = st.columns(2)
        with col_m1:
            patches = sorted(pro["patch"].unique(), key=patch_sort_key, reverse=True)
            sel_matrix_patch = st.selectbox("Matrix Patch", ["All"] + patches, key="matrix_patch")
        with col_m2:
            leagues = sorted(pro["league"].dropna().unique())
            sel_matrix_league = st.selectbox("Matrix League", ["All"] + leagues, key="matrix_league")

        # Apply Filters
        matrix_data = pro.copy()
        if sel_matrix_patch != "All":
            matrix_data = matrix_data[matrix_data["patch"] == sel_matrix_patch]
        if sel_matrix_league != "All":
            matrix_data = matrix_data[matrix_data["league"] == sel_matrix_league]

        # Aggregate across selected filters so each champion appears ONCE
        matrix_data = (
            matrix_data.groupby("champion")
            .agg(
                games_played=("games_played", "sum"),
                wins=("wins", "sum"),
                bans=("bans", "sum"),
                total_games=("total_games", "sum"),
                kda=("kda", "mean"),
                avg_gd15=("avg_gd15", "mean"),
                avg_dpm=("avg_dpm", "mean"),
            )
            .reset_index()
            .assign(
                presence=lambda d: (d["games_played"] + d["bans"]) / d["total_games"].clip(lower=1),
                winrate=lambda d: d["wins"] / d["games_played"].clip(lower=1),
            )
        )


        fig_quad = px.scatter(
            matrix_data,
            x="presence",
            y="winrate",
            size="games_played",
            color="champion",
            color_discrete_map=champion_colors,
            hover_data=["champion", "games_played", "bans", "kda", "avg_gd15", "avg_dpm"],
            labels={"presence": "Presence %", "winrate": "Win Rate %"},
        )


        # Quadrant divider lines (50% Presence, 50% Winrate)
        fig_quad.add_vline(x=0.50, line_dash="dash", line_color="#8888aa")
        fig_quad.add_hline(y=0.50, line_dash="dash", line_color="#8888aa")

        fig_quad.update_layout(
            margin=dict(l=10, r=10, t=10, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(tickformat=".0%"),
            yaxis=dict(tickformat=".0%"),
        )

        st.plotly_chart(fig_quad, width="stretch")

        # ── Full Table ──────────────────────────────
        st.markdown("---")
        st.subheader("📋 Detailed Data Breakdown")

        # 1. Column Header Filter Inputs
        fc1, fc2, fc3 = st.columns(3)
        with fc1:
            patches = sorted(pro["patch"].unique(), key=patch_sort_key, reverse=True)
            tbl_patch = st.selectbox("Filter Patch", ["All"] + patches, key="tbl_patch")
        with fc2:
            leagues = sorted(pro["league"].dropna().unique())
            tbl_league = st.selectbox("Filter League", ["All"] + leagues, key="tbl_league")
        with fc3:
            tbl_champ_search = st.text_input("Search Champion", "", key="tbl_champ")

        # 2. Apply Filters
        table_data = pro.copy()
        if tbl_patch != "All":
            table_data = table_data[table_data["patch"] == tbl_patch]
        if tbl_league != "All":
            table_data = table_data[table_data["league"] == tbl_league]
        if tbl_champ_search:
            table_data = table_data[table_data["champion"].str.contains(tbl_champ_search, case=False, na=False, regex=False)]

        # 3. Render Table with Stats
        st.dataframe(
            table_data[["champion", "patch", "league", "games_played", "wins", "bans", "presence", "winrate", "kda", "avg_gd15", "avg_dpm"]]
            .assign(icon=table_data["champion"].map(lambda c: icon_url(c)))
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
            .background_gradient(subset=["winrate"], cmap="RdYlGn", vmin=0.3, vmax=0.7),
            width="stretch",
            height=450,
            column_config={
                "icon": st.column_config.ImageColumn("", width="small"),
            },
        )



# ════════════════════════════════════════════════════════════════════════
#  TAB 2 — Champion lookup
# ════════════════════════════════════════════════════════════════════════
with tab_lookup:
    pro = load_pro(engine)
    if pro.empty:
        st.info("No data yet — run `python -m ingestion.load_pro_stats` first.")
    else:
        all_champs = sorted(pro["champion"].unique())
        sel_champ = st.selectbox("Champion", all_champs, key="cmp_champ")

        st.markdown(icon_html(sel_champ, 42), unsafe_allow_html=True)

        pro_champ = pro[pro["champion"] == sel_champ].copy()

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
            .sort_index()
        )

        champ_color = champion_colors.get(sel_champ, "#c89b3c")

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
                fig_wr.update_layout(
                    margin=dict(l=10, r=10, t=10, b=10),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                )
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
                fig_pr.update_layout(
                    margin=dict(l=10, r=10, t=10, b=10),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                )
                st.plotly_chart(fig_pr, width="stretch", config={"staticPlot": True})

        st.markdown("---")
        st.subheader("Recent balance changes")

        @st.cache_data(ttl=3600)
        def load_changes(_engine) -> pd.DataFrame:
            with _engine.connect() as conn:
                try:
                    return pd.read_sql(
                        "SELECT patch, champion, category, detail FROM patch_champion_changes ORDER BY patch DESC",
                        conn,
                    )
                except Exception:
                    return pd.DataFrame()

        changes_all = load_changes(engine)
        if changes_all.empty:
            st.info("No balance-change data — run `python -m ingestion.load_patch_changes`.")
        else:
            champ_changes = changes_all[changes_all["champion"] == sel_champ]
            ingested = ", ".join(sorted(changes_all["patch"].map(canonical_patch).unique(), key=patch_sort_key, reverse=True))
            if champ_changes.empty:
                st.caption(f"No balance changes recorded for {sel_champ} in ingested patches ({ingested}).")
            else:
                emoji = {"buff": "🟢", "nerf": "🔴", "bugfix": "🔧", "change": "⚪"}
                for _, r in champ_changes.iterrows():
                    st.markdown(
                        f"**{emoji.get(r['category'], '⚪')} `{canonical_patch(r['patch'])}`** — {r['detail']}"
                    )

        st.markdown("---")
        st.subheader("Full breakdown by patch & league")
        if champ_filtered.empty:
            st.info("No data for this champion / league combination.")
        else:
            st.dataframe(
                champ_filtered[["patch", "league", "games_played", "wins", "winrate", "pick_rate"]]
                .sort_values(["patch", "games_played"], ascending=[False, False])
                .style.format({"winrate": "{:.1%}", "pick_rate": "{:.1%}"})
                .background_gradient(subset=["winrate"], cmap="RdYlGn", vmin=0.3, vmax=0.7),
                width="stretch",
            )


# ════════════════════════════════════════════════════════════════════════
#  TAB 3 — Draft (next action by presence / first-pick rate)
# ════════════════════════════════════════════════════════════════════════
with tab_draft:
    drafts = load_drafts_file()
    pro = load_pro(engine)
    if drafts.empty:
        st.info("No draft data — run `python oracle_elixir.py --csv <oe.csv>` (writes pro_drafts.csv).")
    elif pro.empty:
        st.info("No data yet — run `python -m ingestion.load_pro_stats` first.")
    else:
        st.caption("Fill the board in draft order, then suggest the next ban or pick.")
        patches = sorted(drafts["patch"].unique(), key=patch_sort_key, reverse=True)
        champs = sorted(pro["champion"].dropna().unique())
        with st.form("draft_board"):
            c1, c2, c3 = st.columns(3)
            with c1:
                d_patch = st.selectbox("Patch", patches, key="draft_patch")
            with c2:
                d_league = st.selectbox("League", ["All Major"] + MAJOR_LEAGUES, key="draft_league")
            with c3:
                d_first = st.segmented_control("First pick", ["Blue", "Red"], default="Blue", required=True, key="draft_first")
            st.markdown("**Blue**")
            blue = {}
            bc = st.columns(5)
            for i, col in enumerate(bc, 1):
                with col:
                    blue[f"ban{i}"] = st.selectbox(f"Blue ban {i}", champs, index=None, placeholder="Open", key=f"bb{i}")
            pc = st.columns(5)
            for i, col in enumerate(pc, 1):
                with col:
                    blue[f"pick{i}"] = st.selectbox(f"Blue pick {i}", champs, index=None, placeholder="Open", key=f"bp{i}")
            st.markdown("**Red**")
            red = {}
            rc = st.columns(5)
            for i, col in enumerate(rc, 1):
                with col:
                    red[f"ban{i}"] = st.selectbox(f"Red ban {i}", champs, index=None, placeholder="Open", key=f"rb{i}")
            qc = st.columns(5)
            for i, col in enumerate(qc, 1):
                with col:
                    red[f"pick{i}"] = st.selectbox(f"Red pick {i}", champs, index=None, placeholder="Open", key=f"rp{i}")
            submitted = st.form_submit_button("Suggest next")

        if submitted:
            first = d_first or "Blue"
            slot = next_open_slot(first, blue, red)
            if slot is None:
                st.info("Draft is complete.")
            else:
                action, side, n = slot
                st.subheader(f"Next: {side} {action} {n}")
                taken = {
                    v for team in (blue, red) for v in team.values() if v
                }
                stats = pro[pro["patch"] == d_patch]
                if d_league != "All Major":
                    stats = stats[stats["league"] == d_league]
                else:
                    stats = stats.groupby("champion", as_index=False).agg(presence=("presence", "mean"))
                dsub = drafts[drafts["patch"] == d_patch]
                if d_league != "All Major":
                    dsub = dsub[dsub["league"] == d_league]
                is_fp = action == "pick" and side == first and n == 1
                picks = suggest_next(
                    taken, stats, first_pick=is_fp, first_pick_rate=first_pick_rates(dsub), n=5,
                )
                if not picks:
                    st.info("No remaining champions in the stats pool.")
                else:
                    cols = st.columns(len(picks))
                    for col, (champ, _, reason) in zip(cols, picks):
                        with col:
                            with st.container(border=True):
                                st.markdown(icon_html(champ, 28), unsafe_allow_html=True)
                                st.caption(reason)


