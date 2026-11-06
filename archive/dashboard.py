import importlib
from pathlib import Path
import sys

_ROOT = Path(__file__).resolve().parent.parent
_ARCHIVE = Path(__file__).resolve().parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
if str(_ARCHIVE) not in sys.path:
    sys.path.insert(0, str(_ARCHIVE))

import plotly.express as px
import streamlit as st

# Hot-reload local package modules when their files change on disk so browser
# refreshes always reflect edits in core/, data/, and views/ immediately.
_WATCHED_MODULES = (
    "core.patches",
    "core.usability",
    "core.stats",
    "core.draft_engine",
    "core.explainer",
    "data.repository",
    "data.ddragon",
    "views.components",
    "views.meta_view",
    "views.draft_view",
    "views.tabs_view",
)
_MTIME_CACHE: dict[str, float] = getattr(sys, "_lol_module_mtimes", {})
setattr(sys, "_lol_module_mtimes", _MTIME_CACHE)
_needs_reload = False
for _mod_name in _WATCHED_MODULES:
    _mod = sys.modules.get(_mod_name)
    _mod_file = getattr(_mod, "__file__", None) if _mod else None
    if _mod and _mod_file:
        try:
            _mtime = Path(_mod_file).stat().st_mtime
        except OSError:
            continue
        _prev = _MTIME_CACHE.get(_mod_name)
        if _prev is not None and _mtime > _prev:
            _needs_reload = True
        _MTIME_CACHE[_mod_name] = _mtime
if _needs_reload:
    for _mod_name in _WATCHED_MODULES:
        if _mod_name in sys.modules:
            importlib.reload(sys.modules[_mod_name])
            _f = getattr(sys.modules[_mod_name], "__file__", None)
            if _f:
                _MTIME_CACHE[_mod_name] = Path(_f).stat().st_mtime
    try:
        st.cache_resource.clear()
        st.cache_data.clear()
    except Exception:
        pass

from data.repository import StatsRepository  # noqa: E402
from data.ddragon import DataDragonClient  # noqa: E402
from views.components import UIComponents  # noqa: E402
from views.meta_view import RoleMetaView  # noqa: E402
from views.draft_view import DraftArenaView  # noqa: E402
from views.tabs_view import AnalyticsTabsView  # noqa: E402

# Record initial mtimes on first import
for _mod_name in _WATCHED_MODULES:
    if _mod_name not in _MTIME_CACHE and _mod_name in sys.modules:
        _f = getattr(sys.modules[_mod_name], "__file__", None)
        if _f:
            _MTIME_CACHE[_mod_name] = Path(_f).stat().st_mtime

# ── page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="LoL Champion Stats",
    page_icon=None,
    layout="wide",
)

# ── custom CSS ────────────────────────────────────────────────────────────────
UIComponents.load_css()


# ── cached resource & data helpers ────────────────────────────────────────────
@st.cache_resource
def get_repository() -> StatsRepository:
    return StatsRepository()


@st.cache_resource
def get_ddragon_client() -> DataDragonClient:
    return DataDragonClient()


repo = get_repository()
ddragon = get_ddragon_client()


pro_all = repo.load_pro_stats()
if pro_all.empty:
    st.error("No champion statistics available. Please verify your database connection or pro_champion_stats.csv.")
    st.stop()

# ── color palette ─────────────────────────────────────────────────────────────
_palette = px.colors.qualitative.Dark24 + px.colors.qualitative.Light24
_unique_champs = sorted(pro_all["champion"].unique())
champion_colors = {
    champ: _palette[i % len(_palette)]
    for i, champ in enumerate(_unique_champs)
}

# ── top navbar ────────────────────────────────────────────────────────────────
st.markdown(UIComponents.render_top_nav_html(), unsafe_allow_html=True)

# ── page sections ─────────────────────────────────────────────────────────────
meta_view = RoleMetaView(repo, ddragon)
meta_view.render(pro_all)

draft_view = DraftArenaView(repo, ddragon)
draft_view.render(pro_all)

tabs_view = AnalyticsTabsView(repo, ddragon, champion_colors)
tabs_view.render(pro_all)

# ── footer ────────────────────────────────────────────────────────────────────
st.markdown(UIComponents.render_footer_html(), unsafe_allow_html=True)
