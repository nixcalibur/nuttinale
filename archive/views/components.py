"""UI Presentation helpers and HTML component builders."""
from collections.abc import Callable
import hashlib
from html import escape
from pathlib import Path
import streamlit as st

_BASE_DIR = Path(__file__).resolve().parent.parent
_STYLES_DIR = _BASE_DIR / "styles"
_TEMPLATES_DIR = _BASE_DIR / "templates"

_CHAMP_GRID_HTML = """
<div id="cs-root" class="cs-root">
  <div class="cs-toolbar">
    <div id="cs-roles" class="cs-roles" role="tablist" aria-label="Role filter">
      <button type="button" class="cs-role-btn active" data-role="ALL">ALL</button>
      <button type="button" class="cs-role-btn" data-role="top">TOP</button>
      <button type="button" class="cs-role-btn" data-role="jng">JG</button>
      <button type="button" class="cs-role-btn" data-role="mid">MID</button>
      <button type="button" class="cs-role-btn" data-role="bot">ADC</button>
      <button type="button" class="cs-role-btn" data-role="sup">SUP</button>
    </div>
    <div class="cs-search-wrap">
      <input id="cs-search" type="text" class="cs-search-input" placeholder="Search champion..." autocomplete="off" />
      <button id="cs-search-clear" type="button" class="cs-search-clear" title="Clear search" style="display:none;">&times;</button>
    </div>
  </div>
  <div id="cs-grid" class="cs-grid"></div>
  <div class="cs-footer">
    <div id="cs-selected-info" class="cs-selected-info">
      <span class="cs-placeholder">Click a champion icon above to select (double-click to Lock In)</span>
    </div>
    <button id="cs-lock-btn" type="button" class="cs-lock-btn" disabled>LOCK IN</button>
  </div>
</div>
"""

_CHAMP_GRID_CSS = """
* {
  box-sizing: border-box;
  font-family: 'Sora', -apple-system, BlinkMacSystemFont, sans-serif;
}
.cs-root {
  background: #0f111f;
  border: 1px solid #262b47;
  border-radius: 12px;
  padding: 12px 14px;
  color: #e2e8f0;
  user-select: none;
}
.cs-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
  padding-bottom: 10px;
  margin-bottom: 10px;
  border-bottom: 1px solid #1f243d;
}
.cs-roles {
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
}
.cs-role-btn {
  background: #16192e;
  border: 1px solid #282d4c;
  color: #94a3b8;
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  padding: 6px 11px;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.cs-role-btn:hover {
  color: #e2e8f0;
  border-color: #c89b3c;
}
.cs-role-btn.active {
  background: rgba(200, 155, 60, 0.18);
  color: #c89b3c;
  border-color: #c89b3c;
  box-shadow: 0 0 8px rgba(200, 155, 60, 0.25);
}
.cs-search-wrap {
  position: relative;
  flex: 1;
  min-width: 165px;
  max-width: 240px;
}
.cs-search-input {
  width: 100%;
  background: #151829;
  border: 1px solid #282d4c;
  border-radius: 6px;
  color: #f8fafc;
  font-size: 0.78rem;
  padding: 6px 26px 6px 10px;
  outline: none;
  transition: border-color 0.15s ease;
}
.cs-search-input:focus {
  border-color: #c89b3c;
}
.cs-search-clear {
  position: absolute;
  right: 6px;
  top: 50%;
  transform: translateY(-50%);
  background: transparent;
  border: none;
  color: #94a3b8;
  font-size: 1rem;
  line-height: 1;
  cursor: pointer;
  padding: 0 3px;
}
.cs-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(72px, 1fr));
  gap: 9px;
  max-height: 390px;
  overflow-y: auto;
  padding: 6px 3px;
}
.cs-grid::-webkit-scrollbar {
  width: 7px;
}
.cs-grid::-webkit-scrollbar-track {
  background: #0b0d18;
  border-radius: 4px;
}
.cs-grid::-webkit-scrollbar-thumb {
  background: #282d4c;
  border-radius: 4px;
}
.cs-grid::-webkit-scrollbar-thumb:hover {
  background: #c89b3c;
}
.cs-tile {
  display: flex;
  flex-direction: column;
  align-items: center;
  background: #141728;
  border: 1.5px solid #232742;
  border-radius: 8px;
  padding: 7px 4px 6px 4px;
  cursor: pointer;
  transition: all 0.14s ease;
  position: relative;
}
.cs-tile:hover:not(.taken) {
  border-color: #c89b3c;
  background: #1b2038;
  transform: translateY(-2px);
}
.cs-tile.rec-major-blue {
  border: 2px solid #00b4d8;
  background: linear-gradient(180deg, rgba(0, 180, 216, 0.24) 0%, #14192d 100%);
  box-shadow: 0 0 14px rgba(0, 180, 216, 0.6), inset 0 0 8px rgba(0, 180, 216, 0.2);
}
.cs-tile.rec-major-red {
  border: 2px solid #f43f5e;
  background: linear-gradient(180deg, rgba(244, 63, 94, 0.24) 0%, #241422 100%);
  box-shadow: 0 0 14px rgba(244, 63, 94, 0.6), inset 0 0 8px rgba(244, 63, 94, 0.2);
}
.cs-tile.rec-minor {
  border: 1.5px solid rgba(200, 155, 60, 0.78);
  background: linear-gradient(180deg, rgba(200, 155, 60, 0.13) 0%, #161829 100%);
  box-shadow: 0 0 8px rgba(200, 155, 60, 0.22);
}
.cs-rec-badge {
  font-size: 0.54rem;
  font-weight: 800;
  letter-spacing: 0.04em;
  padding: 1px 5px;
  border-radius: 4px;
  margin-bottom: 4px;
  white-space: nowrap;
  text-transform: uppercase;
  line-height: 1.25;
}
.cs-rec-badge.major-blue {
  background: #00b4d8;
  color: #06131f;
  box-shadow: 0 0 6px rgba(0, 180, 216, 0.55);
}
.cs-rec-badge.major-red {
  background: #f43f5e;
  color: #ffffff;
  box-shadow: 0 0 6px rgba(244, 63, 94, 0.55);
}
.cs-rec-badge.minor {
  background: rgba(200, 155, 60, 0.2);
  color: #e2b755;
  border: 1px solid rgba(200, 155, 60, 0.45);
}
.cs-tile.selected.blue {
  border-color: #38bdf8;
  background: rgba(0, 180, 216, 0.28);
  box-shadow: 0 0 16px rgba(0, 180, 216, 0.85);
}
.cs-tile.selected.red {
  border-color: #fb7185;
  background: rgba(244, 63, 94, 0.28);
  box-shadow: 0 0 16px rgba(244, 63, 94, 0.85);
}
.cs-tile.taken {
  opacity: 0.26;
  filter: grayscale(100%);
  cursor: not-allowed;
}
.cs-avatar-wrap {
  width: 52px;
  height: 52px;
  border-radius: 6px;
  overflow: hidden;
  background: #1c2035;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
}
.cs-avatar {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.cs-avatar-fallback {
  font-size: 0.85rem;
  font-weight: 800;
  color: #64748b;
}
.cs-strike {
  position: absolute;
  width: 140%;
  height: 2px;
  background: #f43f5e;
  transform: rotate(-45deg);
}
.cs-name {
  margin-top: 5px;
  font-size: 0.68rem;
  font-weight: 600;
  color: #cbd5e1;
  max-width: 66px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  text-align: center;
}
.cs-tile.selected .cs-name,
.cs-tile.rec-major-blue .cs-name,
.cs-tile.rec-major-red .cs-name {
  color: #f8fafc;
  font-weight: 800;
}
.cs-empty {
  grid-column: 1 / -1;
  text-align: center;
  padding: 26px 10px;
  color: #64748b;
  font-size: 0.82rem;
}
.cs-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid #1f243d;
}
.cs-selected-info {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 38px;
  overflow: hidden;
  flex: 1;
}
.cs-sel-meta {
  display: flex;
  flex-direction: column;
  gap: 2px;
  overflow: hidden;
}
.cs-sel-top {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.cs-sel-stat {
  font-size: 0.72rem;
  font-weight: 700;
  color: #c89b3c;
  background: rgba(200, 155, 60, 0.14);
  border: 1px solid rgba(200, 155, 60, 0.35);
  padding: 1px 7px;
  border-radius: 5px;
}
.cs-sel-why {
  font-size: 0.71rem;
  color: #94a3b8;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.cs-placeholder {
  font-size: 0.76rem;
  color: #64748b;
}
.cs-sel-icon {
  width: 34px;
  height: 34px;
  border-radius: 6px;
  object-fit: cover;
  border: 1px solid #c89b3c;
}
.cs-sel-name {
  font-size: 0.92rem;
  font-weight: 800;
  color: #f8fafc;
}
.cs-sel-roles {
  font-size: 0.68rem;
  font-weight: 700;
  color: #94a3b8;
  background: #1b2038;
  border: 1px solid #2d3559;
  padding: 2px 6px;
  border-radius: 4px;
  text-transform: uppercase;
}
.cs-lock-btn {
  padding: 9px 22px;
  border-radius: 8px;
  font-size: 0.82rem;
  font-weight: 800;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  cursor: pointer;
  border: 1px solid #334155;
  background: #1e293b;
  color: #64748b;
  transition: all 0.15s ease;
  flex-shrink: 0;
}
.cs-lock-btn:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}
.cs-lock-btn.ready.blue {
  background: linear-gradient(180deg, #00b4d8 0%, #0284c7 100%);
  border-color: #38bdf8;
  color: #ffffff;
  box-shadow: 0 0 12px rgba(0, 180, 216, 0.45);
}
.cs-lock-btn.ready.blue:hover {
  filter: brightness(1.1);
}
.cs-lock-btn.ready.red {
  background: linear-gradient(180deg, #f43f5e 0%, #e11d48 100%);
  border-color: #fb7185;
  color: #ffffff;
  box-shadow: 0 0 12px rgba(244, 63, 94, 0.45);
}
.cs-lock-btn.ready.red:hover {
  filter: brightness(1.1);
}
"""

_CHAMP_GRID_JS = r"""
const instanceState = new WeakMap();

export default function (component) {
  const { data, parentElement, setTriggerValue } = component;
  if (!parentElement || !data) return;

  const rolesContainer = parentElement.querySelector("#cs-roles");
  const searchInput = parentElement.querySelector("#cs-search");
  const searchClear = parentElement.querySelector("#cs-search-clear");
  const gridEl = parentElement.querySelector("#cs-grid");
  const selInfoEl = parentElement.querySelector("#cs-selected-info");
  const lockBtn = parentElement.querySelector("#cs-lock-btn");
  if (!rolesContainer || !searchInput || !gridEl || !selInfoEl || !lockBtn) return;

  let st = instanceState.get(parentElement);
  if (!st) {
    st = {
      roleFilter: "ALL",
      searchQuery: "",
      selectedChamp: null,
      lastTurnKey: null,
    };
    instanceState.set(parentElement, st);
  }

  const champions = Array.isArray(data.champions) ? data.champions : [];
  const sideLower = (data.active_side || "Blue").toLowerCase();
  const actionLabel = (data.active_action || "pick").toUpperCase();
  const slotNum = data.active_n || 1;
  const turnKey = data.turn_key || "";

  if (st.lastTurnKey !== turnKey) {
    st.selectedChamp = null;
    st.searchQuery = "";
    searchInput.value = "";
    if (searchClear) searchClear.style.display = "none";
    st.lastTurnKey = turnKey;
  }

  // Ensure selectedChamp is still available
  if (st.selectedChamp) {
    const found = champions.find(c => c.name === st.selectedChamp);
    if (!found || found.taken) {
      st.selectedChamp = null;
    }
  }

  function renderFooter() {
    const sideUpper = (data.active_side || "Blue").toUpperCase();
    lockBtn.textContent = `LOCK IN ${sideUpper} ${actionLabel} ${slotNum}`;
    lockBtn.className = "cs-lock-btn";
    if (!st.selectedChamp) {
      lockBtn.disabled = true;
      selInfoEl.innerHTML = `<span class="cs-placeholder">Select a champion from the grid for ${sideUpper} ${actionLabel} ${slotNum} (double-click tile to Lock In)</span>`;
      return;
    }
    const cObj = champions.find(c => c.name === st.selectedChamp);
    lockBtn.disabled = false;
    lockBtn.classList.add("ready", sideLower);
    const rolesTxt = cObj && cObj.roles && cObj.roles.length ? cObj.roles.join(" / ") : "FLEX";
    const iconHtml = cObj && cObj.icon
      ? `<img src="${cObj.icon}" alt="" class="cs-sel-icon" />`
      : "";
    const statHtml = cObj && cObj.rec_reason
      ? `<span class="cs-sel-stat">${cObj.rec_reason}</span>`
      : "";
    const whyHtml = cObj && Array.isArray(cObj.rec_why) && cObj.rec_why.length
      ? `<div class="cs-sel-why" title="${cObj.rec_why.join(' • ')}">• ${cObj.rec_why[0]}</div>`
      : "";
    selInfoEl.innerHTML = `
      ${iconHtml}
      <div class="cs-sel-meta">
        <div class="cs-sel-top">
          <span class="cs-sel-name">${st.selectedChamp}</span>
          <span class="cs-sel-roles">${rolesTxt}</span>
          ${statHtml}
        </div>
        ${whyHtml}
      </div>
    `;
  }

  function renderGrid() {
    const q = (st.searchQuery || "").trim().toLowerCase();
    const rf = st.roleFilter || "ALL";
    const filtered = champions.filter(c => {
      if (rf !== "ALL") {
        const croles = Array.isArray(c.roles) ? c.roles : [];
        if (!croles.includes(rf)) return false;
      }
      if (q && !c.name.toLowerCase().includes(q)) {
        return false;
      }
      return true;
    });

    gridEl.innerHTML = "";
    if (filtered.length === 0) {
      const emptyEl = document.createElement("div");
      emptyEl.className = "cs-empty";
      emptyEl.textContent = "No champions match the current role/search filter.";
      gridEl.appendChild(emptyEl);
      return;
    }

    const frag = document.createDocumentFragment();
    for (const c of filtered) {
      const btn = document.createElement("button");
      btn.type = "button";
      const isSel = st.selectedChamp === c.name;
      const recTier = (!c.taken && c.rec_tier) ? ` rec-${c.rec_tier}` : "";
      btn.className = "cs-tile" + recTier + (c.taken ? " taken" : "") + (isSel ? ` selected ${sideLower}` : "");
      if (c.taken) {
        btn.title = `${c.name} (Unavailable)`;
        btn.disabled = true;
      } else if (c.rec_badge) {
        const whyTip = Array.isArray(c.rec_why) && c.rec_why.length ? " | " + c.rec_why.join(" | ") : "";
        btn.title = `${c.name} — ${c.rec_badge}${c.rec_reason ? " (" + c.rec_reason + ")" : ""}${whyTip}`;
      } else {
        btn.title = c.name;
      }

      if (!c.taken && c.rec_badge && c.rec_tier) {
        const badgeSpan = document.createElement("span");
        badgeSpan.className = `cs-rec-badge ${c.rec_tier}`;
        badgeSpan.textContent = c.rec_badge;
        btn.appendChild(badgeSpan);
      }

      const avWrap = document.createElement("div");
      avWrap.className = "cs-avatar-wrap";
      if (c.icon) {
        const img = document.createElement("img");
        img.src = c.icon;
        img.alt = c.name;
        img.loading = "lazy";
        img.className = "cs-avatar";
        avWrap.appendChild(img);
      } else {
        const fb = document.createElement("span");
        fb.className = "cs-avatar-fallback";
        fb.textContent = c.name.slice(0, 2).toUpperCase();
        avWrap.appendChild(fb);
      }
      if (c.taken) {
        const strike = document.createElement("div");
        strike.className = "cs-strike";
        avWrap.appendChild(strike);
      }

      const nameSpan = document.createElement("span");
      nameSpan.className = "cs-name";
      nameSpan.textContent = c.name;

      btn.appendChild(avWrap);
      btn.appendChild(nameSpan);

      if (!c.taken) {
        btn.onclick = () => {
          st.selectedChamp = c.name;
          renderGrid();
          renderFooter();
        };
        btn.ondblclick = () => {
          st.selectedChamp = c.name;
          setTriggerValue("locked_champ", c.name);
        };
      }
      frag.appendChild(btn);
    }
    gridEl.appendChild(frag);
  }

  // Role buttons
  const roleBtns = rolesContainer.querySelectorAll(".cs-role-btn");
  roleBtns.forEach(b => {
    const r = b.getAttribute("data-role") || "ALL";
    b.classList.toggle("active", r === st.roleFilter);
    b.onclick = () => {
      st.roleFilter = r;
      roleBtns.forEach(btn => btn.classList.toggle("active", btn.getAttribute("data-role") === st.roleFilter));
      renderGrid();
    };
  });

  // Search box
  searchInput.oninput = (e) => {
    st.searchQuery = e.target.value || "";
    if (searchClear) {
      searchClear.style.display = st.searchQuery ? "block" : "none";
    }
    renderGrid();
  };

  if (searchClear) {
    searchClear.onclick = () => {
      st.searchQuery = "";
      searchInput.value = "";
      searchClear.style.display = "none";
      renderGrid();
    };
  }

  lockBtn.onclick = () => {
    if (st.selectedChamp) {
      setTriggerValue("locked_champ", st.selectedChamp);
    }
  };

  renderGrid();
  renderFooter();
}
"""

_GRID_HASH = hashlib.md5(
    (_CHAMP_GRID_HTML + _CHAMP_GRID_CSS + _CHAMP_GRID_JS).encode("utf-8")
).hexdigest()[:8]

_CHAMP_SELECT_GRID = st.components.v2.component(
    f"lol_champ_select_grid_{_GRID_HASH}",
    html=_CHAMP_GRID_HTML,
    css=_CHAMP_GRID_CSS,
    js=_CHAMP_GRID_JS,
)

# ════════════════════════════════════════════════════════════════════════
# Interactive Team Role Lineup Component (CCv2 Drag-and-Drop / Click-to-Swap)
# ════════════════════════════════════════════════════════════════════════

_ROLE_LINEUP_HTML = """
<div class="lol-lineup-root">
  <div class="lol-lineup-hint">
    <span class="hint-icon">&#x21C5;</span> Drag & drop or click two slots to swap roles
  </div>
  <div class="lol-lineup-list" id="lineup-list"></div>
</div>
"""

_ROLE_LINEUP_CSS = """
.lol-lineup-root {
  width: 100%;
  box-sizing: border-box;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}
.lol-lineup-hint {
  font-size: 11px;
  color: #94a3b8;
  text-align: center;
  margin-bottom: 8px;
  letter-spacing: 0.04em;
  font-style: italic;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}
.hint-icon {
  font-size: 13px;
  color: #c89b3c;
  font-style: normal;
}
.lol-lineup-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.lol-lineup-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 6px 10px;
  background: #14172a;
  border: 1px solid #282d4c;
  border-radius: 8px;
  transition: all 0.15s ease;
  user-select: none;
  cursor: grab;
  position: relative;
  box-sizing: border-box;
  pointer-events: auto;
}
.lol-lineup-card * {
  pointer-events: none;
}
.lol-lineup-card:active {
  cursor: grabbing;
}
.lol-lineup-card.blue:hover {
  border-color: rgba(0, 180, 216, 0.7);
  box-shadow: 0 0 10px rgba(0, 180, 216, 0.25);
}
.lol-lineup-card.red:hover {
  border-color: rgba(244, 63, 94, 0.7);
  box-shadow: 0 0 10px rgba(244, 63, 94, 0.25);
}
.lol-lineup-card.dragging {
  opacity: 0.45;
  transform: scale(0.98);
}
.lol-lineup-card.drag-over.blue {
  border: 2px dashed #00b4d8 !important;
  background: rgba(0, 180, 216, 0.15) !important;
}
.lol-lineup-card.drag-over.red {
  border: 2px dashed #f43f5e !important;
  background: rgba(244, 63, 94, 0.15) !important;
}
.lol-lineup-card.selected-swap {
  border: 2px solid #facc15 !important;
  box-shadow: 0 0 14px rgba(250, 204, 21, 0.5) !important;
  background: #1e213a !important;
}
.lol-lineup-avatar {
  width: 40px;
  height: 40px;
  border-radius: 6px;
  object-fit: cover;
  box-shadow: 0 2px 5px rgba(0,0,0,0.4);
  flex-shrink: 0;
}
.lol-lineup-empty-avatar {
  width: 40px;
  height: 40px;
  border-radius: 6px;
  background: #1c2035;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #475569;
  font-weight: 700;
  font-size: 11px;
  flex-shrink: 0;
}
.lol-lineup-details {
  display: flex;
  flex-direction: column;
  justify-content: center;
  overflow: hidden;
  flex: 1;
}
.lol-lineup-champ-name {
  font-weight: 800;
  font-size: 13px;
  color: #f8fafc;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.lol-lineup-tag {
  font-size: 10px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #c89b3c;
}
.lol-lineup-swap-btn {
  color: #64748b;
  font-size: 14px;
  padding: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.lol-lineup-card:hover .lol-lineup-swap-btn {
  color: #c89b3c;
}
"""

_ROLE_LINEUP_JS = r"""
const instanceState = new WeakMap();

export default function (component) {
  const { data, parentElement, setTriggerValue } = component;
  if (!parentElement || !data) return;

  const listEl = parentElement.querySelector("#lineup-list");
  if (!listEl) return;

  let st = instanceState.get(parentElement);
  if (!st) {
    st = {
      selectedSwapIdx: null,
      slots: [],
    };
    instanceState.set(parentElement, st);
  }

  const inputSlots = Array.isArray(data.slots) ? data.slots : [];
  st.slots = inputSlots.map(s => ({ ...s }));
  const side = data.side || "Blue";
  const sideLower = side.toLowerCase();

  function triggerReorder() {
    const newOrder = st.slots.map(s => s.champion);
    setTriggerValue("role_order", newOrder);
  }

  function swap(i, j) {
    if (i === j || i < 0 || j < 0 || i >= st.slots.length || j >= st.slots.length) return;
    const tempChamp = st.slots[i].champion;
    const tempIcon = st.slots[i].icon;
    st.slots[i].champion = st.slots[j].champion;
    st.slots[i].icon = st.slots[j].icon;
    st.slots[j].champion = tempChamp;
    st.slots[j].icon = tempIcon;
    render();
    triggerReorder();
  }

  function render() {
    listEl.innerHTML = "";
    st.slots.forEach((item, idx) => {
      const card = document.createElement("div");
      const isSwapSelected = st.selectedSwapIdx === idx;
      card.className = `lol-lineup-card ${sideLower}` + (isSwapSelected ? " selected-swap" : "");
      card.draggable = true;

      // Avatar
      if (item.icon && item.champion) {
        const img = document.createElement("img");
        img.src = item.icon;
        img.alt = item.champion;
        img.className = "lol-lineup-avatar";
        img.draggable = false;
        card.appendChild(img);
      } else {
        const fb = document.createElement("div");
        fb.className = "lol-lineup-empty-avatar";
        fb.textContent = item.role || "";
        card.appendChild(fb);
      }

      // Details
      const details = document.createElement("div");
      details.className = "lol-lineup-details";

      const nameSpan = document.createElement("span");
      nameSpan.className = "lol-lineup-champ-name";
      nameSpan.textContent = item.champion || "NONE";
      details.appendChild(nameSpan);

      const tagSpan = document.createElement("span");
      tagSpan.className = "lol-lineup-tag";
      const roleText = `${side.toUpperCase()} ${item.role}`;
      tagSpan.textContent = isSwapSelected ? `${roleText} \u2022 CLICK 2ND SLOT TO SWAP` : roleText;
      details.appendChild(tagSpan);

      card.appendChild(details);

      // Handle / swap icon
      const handle = document.createElement("div");
      handle.className = "lol-lineup-swap-btn";
      handle.title = "Drag or click to swap with another role";
      handle.textContent = "\u283F";
      card.appendChild(handle);

      // Drag and drop events
      card.ondragstart = (e) => {
        st.draggedIdx = idx;
        card.classList.add("dragging");
        e.dataTransfer.setData("text/plain", String(idx));
        e.dataTransfer.effectAllowed = "move";
      };
      card.ondragend = () => {
        card.classList.remove("dragging");
      };
      card.ondragover = (e) => {
        e.preventDefault();
        card.classList.add("drag-over");
      };
      card.ondragleave = () => {
        card.classList.remove("drag-over");
      };
      card.ondrop = (e) => {
        e.preventDefault();
        card.classList.remove("drag-over");
        const fromStr = e.dataTransfer.getData("text/plain");
        let fromIdx = parseInt(fromStr, 10);
        if (isNaN(fromIdx) && st.draggedIdx !== undefined && st.draggedIdx !== null) {
          fromIdx = st.draggedIdx;
        }
        st.draggedIdx = null;
        if (!isNaN(fromIdx) && fromIdx !== idx) {
          st.selectedSwapIdx = null;
          swap(fromIdx, idx);
        }
      };

      // Click to swap event
      card.onclick = () => {
        if (st.selectedSwapIdx === null) {
          st.selectedSwapIdx = idx;
          render();
        } else if (st.selectedSwapIdx === idx) {
          st.selectedSwapIdx = null;
          render();
        } else {
          const fromIdx = st.selectedSwapIdx;
          st.selectedSwapIdx = null;
          swap(fromIdx, idx);
        }
      };

      listEl.appendChild(card);
    });
  }

  render();
}
"""

_LINEUP_HASH = hashlib.md5(
    (_ROLE_LINEUP_HTML + _ROLE_LINEUP_CSS + _ROLE_LINEUP_JS).encode("utf-8")
).hexdigest()[:8]

_TEAM_ROLE_LINEUP = st.components.v2.component(
    f"lol_team_role_lineup_{_LINEUP_HASH}",
    html=_ROLE_LINEUP_HTML,
    css=_ROLE_LINEUP_CSS,
    js=_ROLE_LINEUP_JS,
)

# ════════════════════════════════════════════════════════════════════════
# Champion Relationship, Counter Web & Tactical Matchup Matrix (CCv2)
# ════════════════════════════════════════════════════════════════════════

_RELATIONSHIP_BOARD_HTML = """
<div class="rb-container">
  <div class="rb-nav-bar">
    <button type="button" class="rb-tab-btn active" data-tab="graph">
      <span class="rb-tab-icon">&#x1F578;&#xFE0F;</span> Matchup & Counter Web
    </button>
    <button type="button" class="rb-tab-btn" data-tab="lanes">
      <span class="rb-tab-icon">&#x2694;&#xFE0F;</span> Lane & Jungle Priority
    </button>
    <button type="button" class="rb-tab-btn" data-tab="matrix">
      <span class="rb-tab-icon">&#x1F4CA;</span> 10-Axis Tactical Matrix
    </button>
  </div>

  <!-- Tab 1: Counter & Synergy Web -->
  <div class="rb-panel active" id="rb-panel-graph">
    <div class="rb-filter-bar">
      <span class="rb-filter-label">Filter View:</span>
      <button type="button" class="rb-chip active" data-filter="all">All Relationships</button>
      <button type="button" class="rb-chip" data-filter="lane">Lane Matchups Only</button>
      <button type="button" class="rb-chip" data-filter="cross">Cross-Map Counters</button>
      <button type="button" class="rb-chip" data-filter="blue">Blue Counters</button>
      <button type="button" class="rb-chip" data-filter="red">Red Counters</button>
      <button type="button" class="rb-chip" data-filter="synergy">Team Combos</button>
    </div>
    <div class="rb-graph-wrapper">
      <div class="rb-nodes-col blue" id="rb-blue-nodes"></div>
      <div class="rb-svg-col">
        <svg id="rb-svg-canvas" width="100%" height="100%"></svg>
      </div>
      <div class="rb-nodes-col red" id="rb-red-nodes"></div>
    </div>
    <div class="rb-legend-bar">
      <div class="rb-legend-item"><span class="rb-legend-line blue"></span> Blue Counters Red</div>
      <div class="rb-legend-item"><span class="rb-legend-line red"></span> Red Counters Blue</div>
      <div class="rb-legend-item"><span class="rb-legend-line gold dashed"></span> Team Synergy Combo</div>
      <div class="rb-legend-tip">&#x1F446; Click any champion to spotlight relationships</div>
    </div>
    <div class="rb-details-section">
      <div class="rb-details-title" id="rb-details-heading">Active Matchup & Counter Breakdown</div>
      <div class="rb-details-grid" id="rb-details-cards"></div>
    </div>
  </div>

  <!-- Tab 2: Lane & Jungle Priority -->
  <div class="rb-panel" id="rb-panel-lanes">
    <div class="rb-lanes-title">Lane-by-Lane Waveclear Priority, 1v1 Trades & Jungle Tempo</div>
    <div class="rb-lanes-list" id="rb-lanes-list"></div>
  </div>

  <!-- Tab 3: 10-Axis Tactical Matrix -->
  <div class="rb-panel" id="rb-panel-matrix">
    <div class="rb-matrix-damage-banner" id="rb-damage-banner"></div>
    <div class="rb-matrix-grid" id="rb-matrix-grid"></div>
  </div>
</div>
"""

_RELATIONSHIP_BOARD_CSS = """
.rb-container {
  width: 100%;
  box-sizing: border-box;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  color: #f1f5f9;
  margin-top: 10px;
}
.rb-nav-bar {
  display: flex;
  gap: 8px;
  border-bottom: 2px solid #1e293b;
  padding-bottom: 8px;
  margin-bottom: 14px;
}
.rb-tab-btn {
  background: rgba(15, 23, 42, 0.6);
  border: 1px solid #334155;
  color: #94a3b8;
  padding: 8px 16px;
  border-radius: 6px;
  font-size: 13px;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.15s ease;
  display: flex;
  align-items: center;
  gap: 6px;
}
.rb-tab-btn:hover {
  color: #f8fafc;
  border-color: #64748b;
  background: rgba(30, 41, 59, 0.8);
}
.rb-tab-btn.active {
  color: #c89b3c;
  border-color: #c89b3c;
  background: rgba(200, 155, 60, 0.12);
  box-shadow: 0 0 10px rgba(200, 155, 60, 0.2);
}
.rb-panel {
  display: none;
}
.rb-panel.active {
  display: block;
}

/* Tab 1: Counter Web */
.rb-filter-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 12px;
  background: #0f172a;
  padding: 8px 12px;
  border-radius: 6px;
  border: 1px solid #1e293b;
}
.rb-filter-label {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  color: #64748b;
  margin-right: 4px;
}
.rb-chip {
  background: #1e293b;
  border: 1px solid #334155;
  color: #cbd5e1;
  font-size: 11px;
  font-weight: 600;
  padding: 4px 10px;
  border-radius: 14px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.rb-chip:hover {
  border-color: #94a3b8;
  color: #ffffff;
}
.rb-chip.active {
  background: #c89b3c;
  border-color: #c89b3c;
  color: #0b0f19;
  font-weight: 700;
}
.rb-graph-wrapper {
  display: flex;
  align-items: stretch;
  background: #090c15;
  border: 1px solid #1e293b;
  border-radius: 8px;
  padding: 12px;
  min-height: 380px;
  position: relative;
}
.rb-nodes-col {
  width: 175px;
  display: flex;
  flex-direction: column;
  justify-content: space-around;
  gap: 10px;
  z-index: 2;
}
.rb-svg-col {
  flex: 1;
  position: relative;
  z-index: 1;
}
.rb-node-card {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 8px;
  background: #141b2d;
  border: 1px solid #232f48;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
  position: relative;
}
.rb-node-card:hover {
  transform: scale(1.02);
}
.rb-node-card.blue {
  border-left: 3px solid #00b4d8;
}
.rb-node-card.blue:hover, .rb-node-card.blue.selected {
  border-color: #00b4d8;
  box-shadow: 0 0 12px rgba(0, 180, 216, 0.4);
  background: #132238;
}
.rb-node-card.red {
  border-right: 3px solid #f43f5e;
}
.rb-node-card.red:hover, .rb-node-card.red.selected {
  border-color: #f43f5e;
  box-shadow: 0 0 12px rgba(244, 63, 94, 0.4);
  background: #2b1622;
}
.rb-node-card.dimmed {
  opacity: 0.35;
}
.rb-node-avatar {
  width: 34px;
  height: 34px;
  border-radius: 4px;
  object-fit: cover;
  flex-shrink: 0;
}
.rb-node-info {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  flex: 1;
}
.rb-node-name {
  font-weight: 700;
  font-size: 12px;
  color: #f8fafc;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.rb-node-meta {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-top: 2px;
}
.rb-node-role {
  font-size: 9px;
  font-weight: 800;
  color: #c89b3c;
  letter-spacing: 0.05em;
}
.rb-node-dmg {
  font-size: 8px;
  font-weight: 700;
  padding: 1px 4px;
  border-radius: 3px;
  text-transform: uppercase;
}
.rb-node-dmg.ad { background: rgba(239, 68, 68, 0.2); color: #f87171; border: 1px solid rgba(239, 68, 68, 0.4); }
.rb-node-dmg.ap { background: rgba(59, 130, 246, 0.2); color: #60a5fa; border: 1px solid rgba(59, 130, 246, 0.4); }
.rb-node-dmg.mixed { background: rgba(168, 85, 247, 0.2); color: #c084fc; border: 1px solid rgba(168, 85, 247, 0.4); }
.rb-node-dmg.tank { background: rgba(34, 197, 94, 0.2); color: #4ade80; border: 1px solid rgba(34, 197, 94, 0.4); }

.rb-legend-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  font-size: 11px;
  color: #94a3b8;
  background: #0f172a;
  border-radius: 6px;
  margin-top: 8px;
  border: 1px solid #1e293b;
}
.rb-legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
}
.rb-legend-line {
  display: inline-block;
  width: 20px;
  height: 3px;
  border-radius: 2px;
}
.rb-legend-line.blue { background: #00b4d8; }
.rb-legend-line.red { background: #f43f5e; }
.rb-legend-line.gold.dashed { background: transparent; border-top: 2px dashed #c89b3c; }
.rb-legend-tip {
  font-style: italic;
  color: #64748b;
}

/* Matchup Cards Grid */
.rb-details-section {
  margin-top: 14px;
}
.rb-details-title {
  font-size: 13px;
  font-weight: 800;
  color: #cbd5e1;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: 8px;
}
.rb-details-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 8px;
}
.rb-card {
  background: #111625;
  border: 1px solid #1e293b;
  border-radius: 6px;
  padding: 10px 12px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.rb-card.blue-counter { border-left: 3px solid #00b4d8; }
.rb-card.red-counter { border-left: 3px solid #f43f5e; }
.rb-card.synergy { border-left: 3px solid #c89b3c; }
.rb-card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 2px;
}
.rb-card-tag {
  font-size: 10px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  padding: 2px 6px;
  border-radius: 3px;
}
.rb-card-tag.blue { background: rgba(0, 180, 216, 0.15); color: #38bdf8; }
.rb-card-tag.red { background: rgba(244, 63, 94, 0.15); color: #fb7185; }
.rb-card-tag.gold { background: rgba(200, 155, 60, 0.15); color: #fbbf24; }
.rb-card-matchup {
  font-size: 12px;
  font-weight: 700;
  color: #f1f5f9;
}
.rb-card-label {
  font-size: 11px;
  font-weight: 700;
  color: #cbd5e1;
}
.rb-card-reason {
  font-size: 11px;
  color: #94a3b8;
  line-height: 1.4;
}

/* Tab 2: Lane Priority */
.rb-lanes-title {
  font-size: 13px;
  font-weight: 800;
  color: #94a3b8;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: 12px;
}
.rb-lanes-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.rb-lane-row {
  background: #111625;
  border: 1px solid #1e293b;
  border-radius: 8px;
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.rb-lane-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid #1e293b;
  padding-bottom: 6px;
}
.rb-lane-badge {
  font-size: 12px;
  font-weight: 800;
  color: #c89b3c;
  background: rgba(0,0,0,0.4);
  padding: 2px 8px;
  border-radius: 4px;
}
.rb-lane-fighters {
  display: flex;
  align-items: center;
  gap: 12px;
}
.rb-fighter {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 700;
}
.rb-fighter.blue { color: #38bdf8; }
.rb-fighter.red { color: #fb7185; }
.rb-vs {
  font-size: 11px;
  color: #64748b;
  font-weight: 800;
}
.rb-lane-metrics {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 10px;
}
.rb-metric-box {
  background: #090c15;
  border-radius: 6px;
  padding: 8px 10px;
  border: 1px solid #1a2234;
}
.rb-metric-title {
  font-size: 10px;
  font-weight: 800;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: 4px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.rb-metric-winner-pill {
  font-size: 9px;
  font-weight: 800;
  padding: 1px 6px;
  border-radius: 3px;
}
.rb-metric-winner-pill.blue { background: rgba(0, 180, 216, 0.2); color: #38bdf8; }
.rb-metric-winner-pill.red { background: rgba(244, 63, 94, 0.2); color: #fb7185; }
.rb-metric-winner-pill.even { background: rgba(148, 163, 184, 0.15); color: #94a3b8; }
.rb-metric-desc {
  font-size: 11px;
  color: #cbd5e1;
  line-height: 1.4;
}

/* Tab 3: Matrix Grid */
.rb-matrix-damage-banner {
  display: flex;
  gap: 12px;
  margin-bottom: 12px;
}
.rb-dmg-pill-card {
  flex: 1;
  background: #111625;
  border: 1px solid #1e293b;
  border-radius: 6px;
  padding: 8px 12px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.rb-dmg-pill-card.blue { border-left: 3px solid #00b4d8; }
.rb-dmg-pill-card.red { border-left: 3px solid #f43f5e; }
.rb-dmg-label { font-size: 11px; font-weight: 700; color: #94a3b8; text-transform: uppercase; }
.rb-dmg-val { font-size: 12px; font-weight: 700; color: #f8fafc; }

.rb-matrix-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  gap: 10px;
}
.rb-matrix-card {
  background: #111625;
  border: 1px solid #1e293b;
  border-radius: 6px;
  padding: 10px 12px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.rb-matrix-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.rb-matrix-title {
  font-size: 12px;
  font-weight: 800;
  color: #f8fafc;
}
.rb-matrix-winner {
  font-size: 10px;
  font-weight: 800;
  padding: 2px 6px;
  border-radius: 3px;
  text-transform: uppercase;
}
.rb-matrix-winner.blue { background: rgba(0, 180, 216, 0.2); color: #38bdf8; }
.rb-matrix-winner.red { background: rgba(244, 63, 94, 0.2); color: #fb7185; }
.rb-matrix-winner.even { background: rgba(148, 163, 184, 0.2); color: #94a3b8; }
.rb-bar-wrap {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 2px 0;
}
.rb-bar-score {
  font-size: 11px;
  font-weight: 800;
  width: 24px;
}
.rb-bar-score.blue { color: #38bdf8; text-align: left; }
.rb-bar-score.red { color: #fb7185; text-align: right; }
.rb-bar-track {
  flex: 1;
  height: 8px;
  background: #1e293b;
  border-radius: 4px;
  display: flex;
  overflow: hidden;
}
.rb-bar-fill-blue { background: #00b4d8; height: 100%; transition: width 0.3s ease; }
.rb-bar-fill-red { background: #f43f5e; height: 100%; transition: width 0.3s ease; }
.rb-matrix-verdict {
  font-size: 11px;
  color: #94a3b8;
  line-height: 1.35;
}
"""

_RELATIONSHIP_BOARD_JS = r"""
const instanceState = new WeakMap();

export default function (component) {
  const { data, parentElement } = component;
  if (!parentElement || !data) return;

  let st = instanceState.get(parentElement);
  if (!st) {
    st = {
      activeTab: "graph",
      activeFilter: "all",
      selectedNode: null,
    };
    instanceState.set(parentElement, st);
  }

  const blueNodes = Array.isArray(data.blue_nodes) ? data.blue_nodes : [];
  const redNodes = Array.isArray(data.red_nodes) ? data.red_nodes : [];
  const counterEdges = Array.isArray(data.counter_edges) ? data.counter_edges : [];
  const synergyEdges = Array.isArray(data.synergy_edges) ? data.synergy_edges : [];
  const laneMatchups = Array.isArray(data.lane_matchups) ? data.lane_matchups : [];
  const dimensions = Array.isArray(data.dimensions) ? data.dimensions : [];
  const dmgBreakdown = data.damage_breakdown || {};

  // Tab switching
  const tabBtns = parentElement.querySelectorAll(".rb-tab-btn");
  tabBtns.forEach(btn => {
    btn.onclick = () => {
      const tabKey = btn.getAttribute("data-tab");
      st.activeTab = tabKey;
      tabBtns.forEach(b => b.classList.toggle("active", b.getAttribute("data-tab") === tabKey));
      parentElement.querySelectorAll(".rb-panel").forEach(p => {
        p.classList.toggle("active", p.id === `rb-panel-${tabKey}`);
      });
      if (tabKey === "graph") {
        renderGraph();
      }
    };
  });

  // Filter chips
  const chips = parentElement.querySelectorAll(".rb-chip");
  chips.forEach(chip => {
    chip.onclick = () => {
      const f = chip.getAttribute("data-filter") || "all";
      st.activeFilter = f;
      chips.forEach(c => c.classList.toggle("active", c.getAttribute("data-filter") === f));
      renderGraph();
    };
  });

  function renderNodes() {
    const bCol = parentElement.querySelector("#rb-blue-nodes");
    const rCol = parentElement.querySelector("#rb-red-nodes");
    if (!bCol || !rCol) return;

    bCol.innerHTML = "";
    rCol.innerHTML = "";

    function makeCard(node) {
      const card = document.createElement("div");
      const isSel = st.selectedNode === node.champion;
      card.className = `rb-node-card ${node.side.toLowerCase()}` + (isSel ? " selected" : "");
      card.setAttribute("data-champ", node.champion);

      const avatar = document.createElement("img");
      avatar.className = "rb-node-avatar";
      avatar.src = node.icon || "";
      avatar.alt = node.champion;
      avatar.loading = "lazy";
      card.appendChild(avatar);

      const info = document.createElement("div");
      info.className = "rb-node-info";

      const nameSpan = document.createElement("span");
      nameSpan.className = "rb-node-name";
      nameSpan.textContent = node.champion;
      info.appendChild(nameSpan);

      const metaDiv = document.createElement("div");
      metaDiv.className = "rb-node-meta";

      const roleSpan = document.createElement("span");
      roleSpan.className = "rb-node-role";
      roleSpan.textContent = node.role;
      metaDiv.appendChild(roleSpan);

      const dmgSpan = document.createElement("span");
      const dmgType = (node.damage_type || "AD").toLowerCase();
      dmgSpan.className = `rb-node-dmg ${dmgType}`;
      dmgSpan.textContent = node.damage_type || "AD";
      metaDiv.appendChild(dmgSpan);

      info.appendChild(metaDiv);
      card.appendChild(info);

      card.onclick = () => {
        st.selectedNode = st.selectedNode === node.champion ? null : node.champion;
        renderGraph();
      };

      return card;
    }

    blueNodes.forEach(n => bCol.appendChild(makeCard(n)));
    redNodes.forEach(n => rCol.appendChild(makeCard(n)));
  }

  function renderGraph() {
    renderNodes();
    const svgEl = parentElement.querySelector("#rb-svg-canvas");
    const wrapper = parentElement.querySelector(".rb-graph-wrapper");
    if (!svgEl || !wrapper) return;

    svgEl.innerHTML = "";

    const wrapRect = wrapper.getBoundingClientRect();
    if (wrapRect.width <= 0 || wrapRect.height <= 0) return;

    // Filter active edges
    const f = st.activeFilter || "all";
    const sel = st.selectedNode;

    let activeCounters = counterEdges.filter(e => {
      if (sel && e.source !== sel && e.target !== sel) return false;
      if (f === "lane" && !e.is_lane) return false;
      if (f === "cross" && e.is_lane) return false;
      if (f === "blue" && e.favored_side !== "Blue") return false;
      if (f === "red" && e.favored_side !== "Red") return false;
      if (f === "synergy") return false;
      return true;
    });

    let activeSynergies = synergyEdges.filter(e => {
      if (sel && e.champ_a !== sel && e.champ_b !== sel) return false;
      if (f === "lane" || f === "cross" || f === "blue" || f === "red") return false;
      return true;
    });

    // Dim non-participating nodes if a node is selected
    if (sel) {
      const activeChamps = new Set([sel]);
      activeCounters.forEach(e => { activeChamps.add(e.source); activeChamps.add(e.target); });
      activeSynergies.forEach(e => { activeChamps.add(e.champ_a); activeChamps.add(e.champ_b); });
      parentElement.querySelectorAll(".rb-node-card").forEach(c => {
        const cName = c.getAttribute("data-champ");
        c.classList.toggle("dimmed", !activeChamps.has(cName));
      });
    } else {
      parentElement.querySelectorAll(".rb-node-card").forEach(c => c.classList.remove("dimmed"));
    }

    // Measure node coordinates relative to svg
    const svgRect = svgEl.getBoundingClientRect();

    function getNodeAnchor(champName, side) {
      const card = parentElement.querySelector(`.rb-node-card[data-champ="${champName}"]`);
      if (!card) return null;
      const r = card.getBoundingClientRect();
      const y = r.top - svgRect.top + (r.height / 2);
      const x = side === "Blue" ? (r.right - svgRect.left) : (r.left - svgRect.left);
      return { x, y };
    }

    // Draw counter edges
    activeCounters.forEach(edge => {
      const isBlueLead = edge.favored_side === "Blue";
      const blueChamp = isBlueLead ? edge.source : edge.target;
      const redChamp = isBlueLead ? edge.target : edge.source;

      const pBlue = getNodeAnchor(blueChamp, "Blue");
      const pRed = getNodeAnchor(redChamp, "Red");
      if (!pBlue || !pRed) return;

      const x1 = isBlueLead ? pBlue.x : pRed.x;
      const y1 = isBlueLead ? pBlue.y : pRed.y;
      const x2 = isBlueLead ? pRed.x : pBlue.x;
      const y2 = isBlueLead ? pRed.y : pBlue.y;

      const dx = (x2 - x1) * 0.45;
      const cx1 = x1 + dx;
      const cy1 = y1;
      const cx2 = x2 - dx;
      const cy2 = y2;

      const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
      path.setAttribute("d", `M ${x1} ${y1} C ${cx1} ${cy1}, ${cx2} ${cy2}, ${x2} ${y2}`);
      path.setAttribute("fill", "none");
      path.setAttribute("stroke", isBlueLead ? "#00b4d8" : "#f43f5e");
      path.setAttribute("stroke-width", edge.strength >= 3 ? "2.6" : "1.8");
      path.setAttribute("opacity", sel ? "0.95" : "0.75");
      svgEl.appendChild(path);
    });

    // Draw synergy arcs (same side curve)
    activeSynergies.forEach(syn => {
      const side = syn.side;
      const p1 = getNodeAnchor(syn.champ_a, side);
      const p2 = getNodeAnchor(syn.champ_b, side);
      if (!p1 || !p2) return;

      const curveOffset = side === "Blue" ? 35 : -35;
      const mx = ((p1.x + p2.x) / 2) + curveOffset;
      const my = (p1.y + p2.y) / 2;

      const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
      path.setAttribute("d", `M ${p1.x} ${p1.y} Q ${mx} ${my}, ${p2.x} ${p2.y}`);
      path.setAttribute("fill", "none");
      path.setAttribute("stroke", "#c89b3c");
      path.setAttribute("stroke-width", "2");
      path.setAttribute("stroke-dasharray", "4,4");
      path.setAttribute("opacity", "0.85");
      svgEl.appendChild(path);
    });

    renderDetails(activeCounters, activeSynergies);
  }

  function renderDetails(activeCounters, activeSynergies) {
    const cardsEl = parentElement.querySelector("#rb-details-cards");
    const headingEl = parentElement.querySelector("#rb-details-heading");
    if (!cardsEl) return;

    cardsEl.innerHTML = "";
    if (headingEl) {
      headingEl.textContent = st.selectedNode
        ? `Relationships for ${st.selectedNode} (${activeCounters.length + activeSynergies.length} found)`
        : `Active Matchup & Counter Breakdown (${activeCounters.length + activeSynergies.length} active)`;
    }

    if (activeCounters.length === 0 && activeSynergies.length === 0) {
      const empty = document.createElement("div");
      empty.className = "rb-card";
      empty.textContent = "No specific counter or synergy edges match the active filters.";
      cardsEl.appendChild(empty);
      return;
    }

    activeCounters.forEach(c => {
      const card = document.createElement("div");
      const sideLower = c.favored_side.toLowerCase();
      card.className = `rb-card ${sideLower}-counter`;

      const head = document.createElement("div");
      head.className = "rb-card-head";

      const tag = document.createElement("span");
      tag.className = `rb-card-tag ${sideLower}`;
      tag.textContent = `${c.favored_side.toUpperCase()} COUNTER`;
      head.appendChild(tag);

      const vs = document.createElement("span");
      vs.className = "rb-card-matchup";
      vs.textContent = `${c.source} vs ${c.target} (${c.source_role})`;
      head.appendChild(vs);

      card.appendChild(head);

      const lbl = document.createElement("div");
      lbl.className = "rb-card-label";
      lbl.textContent = c.label;
      card.appendChild(lbl);

      const reason = document.createElement("div");
      reason.className = "rb-card-reason";
      reason.textContent = c.reason;
      card.appendChild(reason);

      cardsEl.appendChild(card);
    });

    activeSynergies.forEach(s => {
      const card = document.createElement("div");
      card.className = "rb-card synergy";

      const head = document.createElement("div");
      head.className = "rb-card-head";

      const tag = document.createElement("span");
      tag.className = "rb-card-tag gold";
      tag.textContent = `${s.side.toUpperCase()} COMBO`;
      head.appendChild(tag);

      const vs = document.createElement("span");
      vs.className = "rb-card-matchup";
      vs.textContent = `${s.champ_a} + ${s.champ_b}`;
      head.appendChild(vs);

      card.appendChild(head);

      const lbl = document.createElement("div");
      lbl.className = "rb-card-label";
      lbl.textContent = s.label;
      card.appendChild(lbl);

      const reason = document.createElement("div");
      reason.className = "rb-card-reason";
      reason.textContent = s.reason;
      card.appendChild(reason);

      cardsEl.appendChild(card);
    });
  }

  function renderLanesTab() {
    const listEl = parentElement.querySelector("#rb-lanes-list");
    if (!listEl) return;
    listEl.innerHTML = "";

    laneMatchups.forEach(m => {
      const row = document.createElement("div");
      row.className = "rb-lane-row";

      const head = document.createElement("div");
      head.className = "rb-lane-header";

      const badge = document.createElement("span");
      badge.className = "rb-lane-badge";
      badge.textContent = m.role;
      head.appendChild(badge);

      const fighters = document.createElement("div");
      fighters.className = "rb-lane-fighters";

      const bF = document.createElement("span");
      bF.className = "rb-fighter blue";
      bF.textContent = m.blue_champion;
      fighters.appendChild(bF);

      const vsSpan = document.createElement("span");
      vsSpan.className = "rb-vs";
      vsSpan.textContent = "VS";
      fighters.appendChild(vsSpan);

      const rF = document.createElement("span");
      rF.className = "rb-fighter red";
      rF.textContent = m.red_champion;
      fighters.appendChild(rF);

      head.appendChild(fighters);
      row.appendChild(head);

      const metrics = document.createElement("div");
      metrics.className = "rb-lane-metrics";

      // 1. Waveclear & Lane Prio
      const prioBox = document.createElement("div");
      prioBox.className = "rb-metric-box";
      prioBox.innerHTML = `
        <div class="rb-metric-title">
          <span>Early Waveclear Priority</span>
          <span class="rb-metric-winner-pill ${m.lane_prio_winner.toLowerCase()}">${m.lane_prio_winner.toUpperCase()} PRIO</span>
        </div>
        <div class="rb-metric-desc">${m.lane_prio_desc}</div>
      `;
      metrics.appendChild(prioBox);

      // 2. Early Trade Potency
      const earlyBox = document.createElement("div");
      earlyBox.className = "rb-metric-box";
      earlyBox.innerHTML = `
        <div class="rb-metric-title">
          <span>1v1 Trade Potency (0–15m)</span>
          <span class="rb-metric-winner-pill ${m.early_winner.toLowerCase()}">${m.early_winner.toUpperCase()} EDGE</span>
        </div>
        <div class="rb-metric-desc">${m.early_desc}</div>
      `;
      metrics.appendChild(earlyBox);

      // 3. Jungle specific or Sidelane/TF
      if (m.role === "JG") {
        const clrBox = document.createElement("div");
        clrBox.className = "rb-metric-box";
        clrBox.innerHTML = `
          <div class="rb-metric-title">
            <span>Jungle Full Clear Tempo</span>
            <span class="rb-metric-winner-pill ${(m.clear_winner || 'even').toLowerCase()}">${(m.clear_winner || 'EVEN').toUpperCase()} CLEAR</span>
          </div>
          <div class="rb-metric-desc">${m.clear_desc || ''}</div>
        `;
        metrics.appendChild(clrBox);

        const jgPrioBox = document.createElement("div");
        jgPrioBox.className = "rb-metric-box";
        jgPrioBox.innerHTML = `
          <div class="rb-metric-title">
            <span>River / Scuttle Crab Priority</span>
            <span class="rb-metric-winner-pill ${(m.jg_prio_winner || 'even').toLowerCase()}">${(m.jg_prio_winner || 'EVEN').toUpperCase()} DUEL</span>
          </div>
          <div class="rb-metric-desc">${m.jg_prio_desc || ''}</div>
        `;
        metrics.appendChild(jgPrioBox);
      } else {
        const transBox = document.createElement("div");
        transBox.className = "rb-metric-box";
        transBox.innerHTML = `
          <div class="rb-metric-title">
            <span>Mid & Late Game Transition</span>
          </div>
          <div class="rb-metric-desc">${m.mid_late_desc}</div>
        `;
        metrics.appendChild(transBox);
      }

      row.appendChild(metrics);
      listEl.appendChild(row);
    });
  }

  function renderMatrixTab() {
    const bannerEl = parentElement.querySelector("#rb-damage-banner");
    const gridEl = parentElement.querySelector("#rb-matrix-grid");
    if (!bannerEl || !gridEl) return;

    bannerEl.innerHTML = `
      <div class="rb-dmg-pill-card blue">
        <span class="rb-dmg-label">Blue Damage Profile</span>
        <span class="rb-dmg-val">${dmgBreakdown.blue_split || 'Balanced Hybrid'}</span>
      </div>
      <div class="rb-dmg-pill-card red">
        <span class="rb-dmg-label">Red Damage Profile</span>
        <span class="rb-dmg-val">${dmgBreakdown.red_split || 'Balanced Hybrid'}</span>
      </div>
    `;

    gridEl.innerHTML = "";
    dimensions.forEach(d => {
      const card = document.createElement("div");
      card.className = "rb-matrix-card";

      const total = Math.max(d.blue_score + d.red_score, 1);
      const bPct = Math.round((d.blue_score / total) * 100);
      const rPct = 100 - bPct;
      const wLower = (d.winner || "even").toLowerCase();
      const winnerLabel = d.winner === "Even" ? "EVEN MATCHUP" : `${d.winner.toUpperCase()} ADVANTAGE (+${d.diff})`;

      card.innerHTML = `
        <div class="rb-matrix-head">
          <span class="rb-matrix-title">${d.name}</span>
          <span class="rb-matrix-winner ${wLower}">${winnerLabel}</span>
        </div>
        <div class="rb-bar-wrap">
          <span class="rb-bar-score blue">${d.blue_score}</span>
          <div class="rb-bar-track">
            <div class="rb-bar-fill-blue" style="width: ${bPct}%;"></div>
            <div class="rb-bar-fill-red" style="width: ${rPct}%;"></div>
          </div>
          <span class="rb-bar-score red">${d.red_score}</span>
        </div>
        <div class="rb-matrix-verdict">${d.verdict}</div>
      `;
      gridEl.appendChild(card);
    });
  }

  renderGraph();
  renderLanesTab();
  renderMatrixTab();
}
"""

_RELATIONSHIP_HASH = hashlib.md5(
    (_RELATIONSHIP_BOARD_HTML + _RELATIONSHIP_BOARD_CSS + _RELATIONSHIP_BOARD_JS).encode("utf-8")
).hexdigest()[:8]

_CHAMP_RELATIONSHIP_BOARD = st.components.v2.component(
    f"lol_champ_relationship_board_{_RELATIONSHIP_HASH}",
    html=_RELATIONSHIP_BOARD_HTML,
    css=_RELATIONSHIP_BOARD_CSS,
    js=_RELATIONSHIP_BOARD_JS,
)




class UIComponents:
    """Manages custom CSS injection and reusable HTML component markup."""

    @staticmethod
    def get_css_content(filename: str = "main.css") -> str:
        """Reads raw CSS from the styles directory."""
        css_path = _STYLES_DIR / filename
        if css_path.exists():
            return css_path.read_text(encoding="utf-8")
        return ""

    @classmethod
    def get_custom_css(cls, filename: str = "main.css") -> str:
        """Wraps CSS in a <style> tag for Streamlit injection."""
        return f"<style>\n{cls.get_css_content(filename)}\n</style>"

    @classmethod
    def load_css(cls, filename: str = "main.css") -> None:
        """Injects external CSS into the Streamlit app."""
        st.markdown(cls.get_custom_css(filename), unsafe_allow_html=True)

    @staticmethod
    def render_top_nav_html() -> str:
        """Returns the top navigation bar from templates/top_nav.html."""
        nav_path = _TEMPLATES_DIR / "top_nav.html"
        if nav_path.exists():
            return nav_path.read_text(encoding="utf-8")
        return ""

    @staticmethod
    def render_footer_html() -> str:
        """Returns the application footer from templates/footer.html."""
        footer_path = _TEMPLATES_DIR / "footer.html"
        if footer_path.exists():
            return footer_path.read_text(encoding="utf-8")
        return ""

    @staticmethod
    def champion_icon_img_html(url: str | None, size: int = 38, alt: str = "") -> str:
        """Generates a champion icon image element."""
        if not url:
            return ""
        alt_attr = f'alt="{escape(alt, quote=True)}" ' if alt else 'alt="" '
        return (
            f'<img src="{escape(url, quote=True)}" {alt_attr}width="{size}" height="{size}" '
            f'class="champ-icon"/>'
        )

    @classmethod
    def champion_icon_with_name_html(cls, champ: str, url: str | None, size: int = 38) -> str:
        """Renders champion icon alongside the escaped champion name."""
        name = escape(champ)
        if not url:
            return name
        return (
            f'<div class="champ-with-name">'
            f'{cls.champion_icon_img_html(url, size)}'
            f'<span class="champ-name">{name}</span>'
            f'</div>'
        )

    @classmethod
    def brief_rank_icon_html(cls, rank: int, url: str | None, size: int = 46) -> str:
        """Renders the ranked number and champion icon in role meta lists."""
        img = cls.champion_icon_img_html(url, size)
        return (
            f'<div class="brief-rank-group">'
            f'<span class="brief-rank-num">{rank}</span>'
            f'{img}'
            f'</div>'
        )

    @staticmethod
    def balance_badge_html(category: str) -> str:
        """Renders clean text-based tags for balance changes."""
        badges = {
            "buff": ("BUFF", "buff"),
            "nerf": ("NERF", "nerf"),
            "bugfix": ("FIX", "fix"),
            "change": ("ADJUST", "adjust"),
        }
        cat_lower = category.lower()
        label, badge_class = badges.get(cat_lower, (category.upper(), "adjust"))
        return f'<span class="balance-badge {badge_class}">{label}</span>'

    @staticmethod
    def role_badge_html(roles: tuple[str, ...] | list[str] | str | None) -> str:
        """Returns styled HTML badge for champion roles (e.g. JNG or MID / TOP FLEX)."""
        if not roles:
            return ""
        if isinstance(roles, str):
            roles_list = [r.strip().upper() for r in roles.split(",") if r.strip()]
        else:
            roles_list = [r.upper() for r in roles if r]
        if not roles_list:
            return ""
        if len(roles_list) > 1:
            text = f"{' / '.join(roles_list)} FLEX"
            return f'<span class="role-badge flex">{escape(text)}</span>'
        return f'<span class="role-badge">{escape(roles_list[0])}</span>'

    @classmethod
    def champion_header_with_role_html(
        cls,
        champ: str,
        url: str | None,
        roles: tuple[str, ...] | list[str] | str | None,
        size: int = 38,
    ) -> str:
        """Renders champion icon, bold name, and role/flex badge together in a flex row."""
        icon_html = cls.champion_icon_img_html(url, size=size, alt=champ)
        badge_html = cls.role_badge_html(roles)
        return (
            f'<div class="champ-header-row">'
            f'{icon_html}'
            f'<span class="champ-name">{escape(champ)}</span>'
            f'{badge_html}'
            f'</div>'
        )

    @staticmethod
    def render_lol_ban_slot_html(slot_label: str, champ: str | None, url: str | None, is_active: bool, side: str) -> str:
        """Renders a 44x44 square ban slot with champion portrait and diagonal strike when filled."""
        side_lower = side.lower()
        classes = ["lol-ban-slot", side_lower]
        if is_active:
            classes.append("active")
        if champ:
            classes.append("filled")
        cls_str = " ".join(classes)

        if champ and url:
            return (
                f'<div class="{cls_str}" title="{escape(champ)} ({slot_label})">'
                f'<img src="{escape(url, quote=True)}" alt="{escape(champ, quote=True)}" class="lol-ban-img"/>'
                f'<div class="lol-ban-strike"></div>'
                f'</div>'
            )
        return (
            f'<div class="{cls_str}">'
            f'<span class="lol-ban-badge-txt">{escape(slot_label)}</span>'
            f'</div>'
        )

    @staticmethod
    def render_lol_pick_card_html(slot_label: str, champ: str | None, url: str | None, is_active: bool, side: str) -> str:
        """Renders a wide horizontal hero pick card in League client broadcast style."""
        side_lower = side.lower()
        classes = ["lol-pick-card", side_lower]
        if is_active:
            classes.append("active")
        if not champ:
            classes.append("empty")
        cls_str = " ".join(classes)

        tag_txt = f"{side.upper()} {slot_label.upper()}"
        if is_active:
            tag_txt += " &bull; LOCKING IN..."

        if champ and url:
            avatar_html = f'<img src="{escape(url, quote=True)}" alt="{escape(champ, quote=True)}" class="lol-pick-avatar"/>'
            name_txt = escape(champ)
        else:
            avatar_html = f'<div class="lol-pick-empty-avatar">{escape(slot_label)}</div>'
            name_txt = "CHOOSING..." if is_active else "WAITING..."

        return (
            f'<div class="{cls_str}">'
            f'{avatar_html}'
            f'<div class="lol-pick-details">'
            f'<span class="lol-pick-champ-name">{name_txt}</span>'
            f'<span class="lol-pick-tag">{tag_txt}</span>'
            f'</div>'
            f'</div>'
        )

    @staticmethod
    def render_snake_progress_html(current_turn: int, total_turns: int = 20, active_side: str = "Blue") -> str:
        """Renders a 20-segment snake draft progress bar highlighting the active turn."""
        side_lower = active_side.lower()
        segs = []
        for i in range(1, total_turns + 1):
            if i < current_turn:
                segs.append('<div class="lol-snake-seg done"></div>')
            elif i == current_turn:
                segs.append(f'<div class="lol-snake-seg current {side_lower}"></div>')
            else:
                segs.append('<div class="lol-snake-seg"></div>')
        return f'<div class="lol-snake-track">{"".join(segs)}</div>'

    @staticmethod
    def render_meta_stat_pills_html(presence: float, winrate: float) -> str:
        """Renders presence and winrate pills for Current META by Role."""
        pres_str = f"{presence:.0%}"
        wr_str = f"{winrate:.0%}"
        return (
            f'<div class="meta-stat-pills compact">'
            f'<span class="meta-stat-pill presence" title="Presence: {presence:.1%}">{pres_str}</span>'
            f'<span class="meta-stat-pill winrate" title="Winrate: {winrate:.1%}">{wr_str}</span>'
            f'</div>'
        )

    @staticmethod
    def build_turn_recommendations(
        picks: list[tuple[str, float, str]],
        active_side: str,
        active_action: str,
        active_n: int,
        why_getter: Callable[[str], list[str]] | None = None,
    ) -> dict[str, dict]:
        """Maps recommended champions to in-grid highlight tiers (major-blue, major-red, minor)."""
        is_blue_fp1 = active_action == "pick" and active_side == "Blue" and active_n == 1
        is_red_early = active_action == "pick" and active_side == "Red" and active_n in (1, 2)

        recs: dict[str, dict] = {}
        for idx, (champ, _, reason) in enumerate(picks, 1):
            if is_blue_fp1 and idx == 1:
                tier = "major-blue"
                badge = "★ 1ST PICK"
            elif is_red_early and idx in (1, 2):
                tier = "major-red"
                badge = f"★ R{active_n} PICK"
            else:
                tier = "minor"
                badge = f"REC #{idx}"

            recs[champ] = {
                "rank": idx,
                "tier": tier,
                "badge": badge,
                "reason": reason,
                "why": why_getter(champ)[:2] if why_getter else [],
            }
        return recs

    @staticmethod
    def build_champion_grid_payload(
        champs: list[str],
        all_taken: set[str],
        champ_roles: dict[str, tuple[str, ...]],
        icon_getter: Callable[[str], str | None],
        recommendations: dict[str, dict] | None = None,
    ) -> list[dict]:
        """Builds the serialized champion list for the League Champion Select icon grid.
        Recommended champions are ordered first by recommendation rank, followed by remaining champions A-Z.
        """
        recs = recommendations or {}
        ordered_champs = sorted(
            champs,
            key=lambda c: (0, recs[c]["rank"], c) if (c in recs and c not in all_taken) else (1, 999, c),
        )
        payload = []
        for c in ordered_champs:
            roles = champ_roles.get(c, ())
            rinfo = recs.get(c) if c not in all_taken else None
            payload.append({
                "name": c,
                "icon": icon_getter(c) or "",
                "roles": list(roles),
                "taken": c in all_taken,
                "rec_rank": rinfo["rank"] if rinfo else None,
                "rec_tier": rinfo["tier"] if rinfo else "",
                "rec_badge": rinfo["badge"] if rinfo else "",
                "rec_reason": rinfo["reason"] if rinfo else "",
                "rec_why": rinfo.get("why", []) if rinfo else [],
            })
        return payload

    @classmethod
    def render_champion_select_grid(
        cls,
        *,
        champs: list[str],
        all_taken: set[str],
        champ_roles: dict[str, tuple[str, ...]],
        icon_getter: Callable[[str], str | None],
        active_side: str,
        active_action: str,
        active_n: int,
        active_key: str,
        on_lock: Callable[[str, str], None],
        recommendations: dict[str, dict] | None = None,
    ) -> None:
        """Mounts the interactive League Champion Select Icon Grid (CCv2) for the current turn."""
        grid_key = "lol_champ_select_grid_widget"
        payload = cls.build_champion_grid_payload(
            champs, all_taken, champ_roles, icon_getter, recommendations=recommendations
        )

        def _handle_locked_champ() -> None:
            comp_state = st.session_state.get(grid_key)
            locked = None
            if isinstance(comp_state, dict):
                locked = comp_state.get("locked_champ")
            elif comp_state is not None:
                locked = getattr(comp_state, "locked_champ", None)
            if locked and locked not in all_taken:
                on_lock(active_key, locked)

        _CHAMP_SELECT_GRID(
            key=grid_key,
            data={
                "champions": payload,
                "active_side": active_side,
                "active_action": active_action,
                "active_n": active_n,
                "turn_key": active_key,
            },
            on_locked_champ_change=_handle_locked_champ,
        )

    @classmethod
    def render_completed_team_lineup(
        cls,
        *,
        side: str,
        role_order: list[str],
        icon_getter: Callable[[str], str | None],
        on_reorder: Callable[[list[str]], None],
    ) -> None:
        """Mounts the interactive League role lineup reordering board (CCv2) for Blue or Red team."""
        role_names = ["TOP", "JG", "MID", "ADC", "SUP"]
        slots = []
        for r_name, champ in zip(role_names, role_order):
            slots.append({
                "role": r_name,
                "champion": champ or "",
                "icon": icon_getter(champ) or "" if champ else "",
            })

        widget_key = f"lol_lineup_{side.lower()}"

        def _handle_reorder() -> None:
            comp_state = st.session_state.get(widget_key)
            new_order = None
            if isinstance(comp_state, dict):
                new_order = comp_state.get("role_order")
            elif comp_state is not None:
                new_order = getattr(comp_state, "role_order", None)
            if new_order and isinstance(new_order, list) and len(new_order) == 5:
                on_reorder(new_order)

        _TEAM_ROLE_LINEUP(
            key=widget_key,
            data={
                "side": side,
                "slots": slots,
            },
            on_role_order_change=_handle_reorder,
        )

        current_state = st.session_state.get(widget_key)
        new_val = None
        if isinstance(current_state, dict):
            new_val = current_state.get("role_order")
        elif current_state is not None:
            new_val = getattr(current_state, "role_order", None)
        if new_val and isinstance(new_val, list) and len(new_val) == 5:
            return new_val
        return role_order

    @classmethod
    def render_relationship_board(
        cls,
        matchup_data: dict,
        icon_getter: Callable[[str], str | None],
        key: str = "lol_champ_relationship_board_widget",
    ) -> None:
        """Mounts the interactive Champion Relationship Diagram, Counter Web,
        Lane/Jungle Priority Breakdown, and 10-Dimension Tactical Matrix (CCv2).
        """
        b_nodes = []
        for n in matchup_data.get("blue_nodes", []):
            item = dict(n)
            item["icon"] = icon_getter(n["champion"]) or ""
            b_nodes.append(item)

        r_nodes = []
        for n in matchup_data.get("red_nodes", []):
            item = dict(n)
            item["icon"] = icon_getter(n["champion"]) or ""
            r_nodes.append(item)

        payload = {
            "blue_nodes": b_nodes,
            "red_nodes": r_nodes,
            "counter_edges": matchup_data.get("counter_edges", []),
            "synergy_edges": matchup_data.get("synergy_edges", []),
            "lane_matchups": matchup_data.get("lane_matchups", []),
            "dimensions": matchup_data.get("dimensions", []),
            "damage_breakdown": matchup_data.get("damage_breakdown", {}),
        }

        _CHAMP_RELATIONSHIP_BOARD(
            key=key,
            data=payload,
        )

    @classmethod
    def render_draft_verdict_html(cls, analysis: dict) -> str:
        """Renders comprehensive post-draft verdict: win probabilities, styles, advantages, and disadvantages."""
        b_pct = analysis.get("blue_win_prob", 50)
        r_pct = analysis.get("red_win_prob", 50)
        favored = analysis.get("favored_side", "Even")
        summary = escape(analysis.get("verdict_summary", ""))

        fav_badge_cls = favored.lower()
        fav_label = f"{favored.upper()} FAVORED" if favored != "Even" else "EVEN MATCHUP"

        blue_data = analysis.get("blue", {})
        red_data = analysis.get("red", {})

        def _render_team_card(side: str, data: dict) -> str:
            side_lower = side.lower()
            side_color = "#00b4d8" if side == "Blue" else "#f43f5e"
            styles = data.get("styles", [])
            style_tags = "".join(f'<span class="lol-verdict-style-tag">{escape(s)}</span>' for s in styles)

            adv_lis = "".join(
                f'<li class="lol-verdict-li adv"><span class="lol-verdict-bullet adv">+</span> {escape(a)}</li>'
                for a in data.get("advantages", [])
            )
            dis_lis = "".join(
                f'<li class="lol-verdict-li dis"><span class="lol-verdict-bullet dis">&minus;</span> {escape(d)}</li>'
                for d in data.get("disadvantages", [])
            )

            wr_str = f"{data.get('avg_adj_wr', 0.50):.1%} Adj WR"
            gd_val = data.get("total_gd15", 0.0)
            gd_str = f"{gd_val:+.0f} GD@15"

            off_roles = data.get("off_roles", [])
            if not off_roles:
                role_pill = '<span class="lol-verdict-stat-pill" style="background: rgba(16, 185, 129, 0.15); color: #10b981; border: 1px solid rgba(16, 185, 129, 0.3);">5/5 Optimal Roles</span>'
            else:
                role_pill = f'<span class="lol-verdict-stat-pill" style="background: rgba(244, 63, 94, 0.18); color: #fb7185; border: 1px solid rgba(244, 63, 94, 0.4);">{len(off_roles)} Off-Role Swap(s)</span>'

            return (
                f'<div class="lol-verdict-team-card {side_lower}">'
                f'<div class="lol-verdict-team-head">'
                f'<span class="lol-verdict-team-name" style="color: {side_color};">{side.upper()} COMPOSITION</span>'
                f'<div class="lol-verdict-stat-pills">'
                f'{role_pill}'
                f'<span class="lol-verdict-stat-pill wr">{wr_str}</span>'
                f'<span class="lol-verdict-stat-pill gd">{gd_str}</span>'
                f'</div>'
                f'</div>'
                f'<div class="lol-verdict-subheading">Strong At</div>'
                f'<div class="lol-verdict-style-row">{style_tags}</div>'
                f'<div class="lol-verdict-subheading adv">Key Advantages</div>'
                f'<ul class="lol-verdict-ul">{adv_lis}</ul>'
                f'<div class="lol-verdict-subheading dis">Vulnerabilities & Disadvantages</div>'
                f'<ul class="lol-verdict-ul">{dis_lis}</ul>'
                f'</div>'
            )

        blue_card = _render_team_card("Blue", blue_data)
        red_card = _render_team_card("Red", red_data)

        return (
            f'<div class="lol-verdict-container">'
            f'<div class="lol-verdict-top-banner">'
            f'<div class="lol-verdict-bar-labels">'
            f'<span class="lol-verdict-side-label blue">Blue Team &bull; {b_pct}%</span>'
            f'<span class="lol-verdict-favored-pill {fav_badge_cls}">{fav_label}</span>'
            f'<span class="lol-verdict-side-label red">{r_pct}% &bull; Red Team</span>'
            f'</div>'
            f'<div class="lol-verdict-prob-bar">'
            f'<div class="lol-verdict-prob-blue" style="width: {b_pct}%;"></div>'
            f'<div class="lol-verdict-prob-red" style="width: {r_pct}%;"></div>'
            f'</div>'
            f'<div class="lol-verdict-summary">{summary}</div>'
            f'</div>'
            f'<div class="lol-verdict-grid">'
            f'{blue_card}'
            f'{red_card}'
            f'</div>'
            f'</div>'
        )

    @staticmethod
    def render_kpi_strip_html(metrics: list[tuple[str, str, str | None]]) -> str:
        """Renders an esports telemetry badge strip."""
        cards = []
        for label, val, color in metrics:
            color_style = f' style="color: {color};"' if color and color.startswith("#") else ""
            cls_extra = f" {color}" if color and not color.startswith("#") else ""
            cards.append(
                f'<div class="scout-kpi-card{cls_extra}">'
                f'<span class="scout-kpi-val"{color_style}>{escape(val)}</span>'
                f'<span class="scout-kpi-lbl">{escape(label)}</span>'
                f'</div>'
            )
        return f'<div class="scout-kpi-strip">{"".join(cards)}</div>'

    @staticmethod
    def render_ratings_bars_html(ratings: list[tuple[str, str, int]]) -> str:
        """Renders 1-10 rating meters for champion scouting."""
        rows = []
        for _, name, score in ratings:
            pct = int(min(max(score, 1), 10) * 10)
            fill_color = "#10b981" if score >= 8 else ("#38bdf8" if score >= 6 else ("#c89b3c" if score >= 4 else "#f43f5e"))
            rows.append(
                f'<div class="scout-meter-row">'
                f'<div class="scout-meter-lbl-wrap">'
                f'<span class="scout-meter-name">{escape(name)}</span>'
                f'<span class="scout-meter-score" style="color: {fill_color};">{score}/10</span>'
                f'</div>'
                f'<div class="scout-meter-track">'
                f'<div class="scout-meter-fill" style="width: {pct}%; background: {fill_color};"></div>'
                f'</div>'
                f'</div>'
            )
        return f'<div class="scout-meters-box">{"".join(rows)}</div>'
